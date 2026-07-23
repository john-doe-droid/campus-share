import os
import sys
import traceback
from pathlib import Path

# 详细错误日志：Vercel 会在函数日志中显示 stderr 输出
print("[api/index] Python starting up", flush=True)
print(f"[api/index] VERCEL={os.getenv('VERCEL')}", flush=True)
print(f"[api/index] sys.version={sys.version}", flush=True)

try:
    # 添加 backend 到 Python 路径
    backend_path = str(Path(__file__).resolve().parent.parent / "backend")
    print(f"[api/index] adding to sys.path: {backend_path}", flush=True)
    sys.path.insert(0, backend_path)

    # Vercel 环境变量默认值
    os.environ.setdefault("SECRET_KEY", "vercel-deploy-key-change-in-production")
    os.environ.setdefault("CORS_ORIGINS", "https://campus-share-k58t.vercel.app")

    print("[api/index] importing app.main...", flush=True)
    from app.main import app
    print("[api/index] app.main imported successfully", flush=True)

    print("[api/index] importing mangum...", flush=True)
    from mangum import Mangum
    print("[api/index] mangum imported successfully", flush=True)

    # lifespan="off"：Vercel serverless 不支持 ASGI lifespan 事件，必须关闭
    handler = Mangum(app, lifespan="off")
    print("[api/index] handler created", flush=True)

except Exception as e:
    # 把所有错误都打到 stderr，Vercel 会在函数日志里显示
    print(f"[api/index] FATAL ERROR during init: {e}", flush=True)
    print(traceback.format_exc(), flush=True)
    raise
