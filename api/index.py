import os
import sys
import traceback
from pathlib import Path

# 添加 backend 到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

os.environ.setdefault("SECRET_KEY", "vercel-deploy-key")
os.environ.setdefault("CORS_ORIGINS", "https://campus-share-k58t.vercel.app")

try:
    from app.main import app
except Exception as e:
    # import 失败时创建能返回错误信息的诊断 app
    from fastapi import FastAPI
    error_info = traceback.format_exc()
    app = FastAPI()

    @app.get("/api/health")
    async def health():
        return {"error": "import failed", "type": type(e).__name__, "msg": str(e), "trace": error_info[-800:]}

from mangum import Mangum
# lifespan="off" 关闭 ASGI lifespan 事件（Vercel serverless 不支持）
handler = Mangum(app, lifespan="off")
