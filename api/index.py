import os
import sys
from pathlib import Path

# 添加 backend 到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

# Vercel 环境变量默认值
os.environ.setdefault("SECRET_KEY", "vercel-deploy-key-change-in-production")
os.environ.setdefault("CORS_ORIGINS", "https://campus-share-k58t.vercel.app")

from app.main import app
from mangum import Mangum

# lifespan="off"：Vercel serverless 不支持 ASGI lifespan 事件，必须关闭
handler = Mangum(app, lifespan="off")
