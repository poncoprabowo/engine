from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import text
from jose import jwt

from db.session import get_db
from api.deps import SECRET_KEY, ALGORITHM

router = APIRouter(tags=["Auth"])


@router.post("/auth/login")
def login(data: dict, db=Depends(get_db)):
    user = db.execute(
        text("""
            SELECT username, role
            FROM users
            WHERE username = :u
        """),
        {"u": data["username"]}
    ).mappings().first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    payload = {
        "sub": user["username"],
        "role": user["role"]
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"]
    }
