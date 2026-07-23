from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/test")
def test():
    """验证 Vercel Python + FastAPI 原生 ASGI 是否可用"""
    return {"status": "ok", "message": "FastAPI on Vercel works!"}


@app.post("/api/users/register")
def register():
    return {"id": 1, "student_id": "2025301000001", "name": "测试用户", "phone": "13800000001", "credit_score": 100}


@app.post("/api/users/login")
def login():
    return {"access_token": "fake-token", "token_type": "bearer"}


@app.get("/api/users/me")
def me():
    return {"id": 1, "student_id": "2025301000001", "name": "测试用户", "phone": "13800000001", "credit_score": 100}


@app.get("/api/items/")
def list_items():
    return []


@app.get("/api/rentals/my")
def my_rentals():
    return []


@app.get("/api/rentals/requests")
def requests():
    return []
