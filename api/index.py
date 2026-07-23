import json
import sys
import os
import traceback
from pathlib import Path

# 添加 backend 到 Python 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
os.environ.setdefault("SECRET_KEY", "vercel-deploy-key")
os.environ.setdefault("CORS_ORIGINS", "*")

# 延迟初始化——只在第一次请求时尝试导入
_app = None
_import_error = None


def _get_app():
    """懒加载 FastAPI app（避免冷启动导入失败导致整个函数挂掉）。"""
    global _app, _import_error
    if _app is not None:
        return _app
    if _import_error is not None:
        raise _import_error
    try:
        from app.main import app
        _app = app
        return _app
    except Exception as e:
        _import_error = (type(e).__name__, str(e), traceback.format_exc())
        raise


def handler(request, context=None):
    """
    Vercel Serverless Function handler（Lambda 兼容模式）。
    这是 Vercel 最早的 Python 格式，兼容性最好。
    """
    try:
        method = request.get("method", "GET")
        path = request.get("path", "/")

        # 尝试使用 FastAPI
        app = _get_app()
        from mangum import Mangum
        mangum = Mangum(app, lifespan="off")
        return mangum(request, context)

    except Exception as e:
        error_name = type(e).__name__
        error_msg = str(e)
        tb = traceback.format_exc()

        # 诊断模式：返回详细错误
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "error": "server_error",
                "type": error_name,
                "message": error_msg,
                "trace": tb.split("\n")[-10:],
                "py_ver": sys.version,
                "sys_path": sys.path[:3],
                "vercel_env": dict(os.environ).get("VERCEL"),
            }, ensure_ascii=False),
        }
