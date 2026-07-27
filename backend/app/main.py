import logging
import os
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

# 从项目根目录加载环境变量，优先 .env，不存在则尝试 .env.local
env_path = Path(__file__).resolve().parent.parent / ".env"
if not env_path.exists():
    env_path = Path(__file__).resolve().parent.parent / ".env.local"
load_dotenv(dotenv_path=env_path)

from app.database import Base, engine, get_db
from app.routers import items, rentals, reviews, upload, users

Base.metadata.create_all(bind=engine)

# 确保上传目录存在
# Vercel / Serverless：必须在可写目录（/tmp），否则会因为只读文件系统失败
if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
    WRITABLE_DIR = Path("/tmp")
else:
    WRITABLE_DIR = Path(__file__).resolve().parent.parent

STATIC_DIR = WRITABLE_DIR / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 确保日志目录存在
LOGS_DIR = WRITABLE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# 前端构建产物目录（main.py 位于 backend/app，需向上回退三级到项目根目录）
FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

# 配置日志：同时输出到文件和控制台，使用 RotatingFileHandler 限制文件大小
log_handler = RotatingFileHandler(
    LOGS_DIR / "app.log",
    maxBytes=10 * 1024 * 1024,  # 10MB
    backupCount=5,
    encoding="utf-8",
)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        log_handler,
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# 生产环境关闭 API 文档，防止暴露接口
app = FastAPI(title="校园共享平台", docs_url=None, redoc_url=None)


# 请求日志中间件：记录请求方法、路径、状态码和耗时
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} {response.status_code} {process_time:.3f}s")
    return response


# 安全响应头中间件：防护 XSS、MIME 嗅探、点击劫持等常见 Web 攻击
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # 仅在请求实际通过 HTTPS 时添加 HSTS 头，兼容反向代理后的 X-Forwarded-Proto
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    if proto == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# 全局异常处理：记录未捕获异常并返回统一错误响应
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "服务器内部错误"})


# CORS 允许来源通过环境变量配置，生产环境应设置为具体域名
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
allow_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(users.router)
app.include_router(items.router)
app.include_router(rentals.router)
app.include_router(reviews.router)
app.include_router(upload.router)


# 健康检查接口：同时验证数据库是否可连接
@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    """健康检查接口，用于 Render 等平台监控服务状态，同时验证数据库连通性。"""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        logger.error(f"健康检查数据库连接失败: {exc}")
        raise HTTPException(status_code=503, detail="数据库连接异常")


# 挂载上传文件静态目录
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 挂载前端构建产物中的静态资源
if (FRONTEND_DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST_DIR / "assets"), name="frontend_assets")

# 处理前端路由刷新：所有非 API/非 static 路径返回 index.html
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api") or full_path.startswith("static"):
        raise HTTPException(status_code=404, detail="Not found")

    index_path = FRONTEND_DIST_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)

    raise HTTPException(status_code=404, detail="前端资源未找到")
