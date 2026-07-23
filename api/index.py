import os
import sys
from pathlib import Path

# 添加 backend 到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

# Vercel 环境变量默认值
os.environ.setdefault("SECRET_KEY", "vercel-deploy-key-change-in-production")
os.environ.setdefault("CORS_ORIGINS", "https://campus-share.vercel.app")

from app.main import app
from mangum import Mangum

handler = Mangum(app)
