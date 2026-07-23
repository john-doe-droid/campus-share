import os
import sys
import traceback
from pathlib import Path

# 添加 backend 到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

# Vercel 环境变量默认值
os.environ.setdefault("SECRET_KEY", "vercel-deploy-key-change-in-production")
os.environ.setdefault("CORS_ORIGINS", "https://campus-share-k58t.vercel.app")

try:
    from app.main import app
except Exception as e:
    # 如果 import 失败，创建一个能返回错误信息的简易 app
    from fastapi import FastAPI
    error_info = f"{type(e).__name__}: {e}\n\n{traceback.format_exc()}"

    app = FastAPI()

    @app.get("/api/health")
    async def health():
        return {"error": "app.main import failed", "detail": error_info.split("\n")[-5:]}

    @app.get("/{path:path}")
    async def catch_all(path: str):
        return {"error": "app.main import failed", "type": type(e).__name__, "msg": str(e)}

# Vercel 新版 Python 运行时原生支持 ASGI，直接暴露 FastAPI app 即可
# 不需要 Mangum 包装
