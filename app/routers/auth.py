from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models import User
from app.schemas import UserRegister, UserLogin
from app.security import hash_password, verify_password
from app.dependencies import get_current_user

router = APIRouter(prefix = '/auth', tags = ['Auth'])

@router.post("/register")
def register(data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.scalar(
        select(User).where(User.login == data.login)
    )

    if existing_user is not None:
        raise HTTPException(
            status_code = 409,
            detail = "User with that login already exists."
        )

    new_user = User(
        name=data.name,
        class_num=data.class_num,
        login=data.login,
        password_hash=hash_password(data.password),
        role="student"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "Регистрация прошла успешно",
        "user_id": new_user.user_id
    }

@router.post("/login")
def login_user(data: UserLogin, request: Request, db : Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(
            User.login == data.login,
            User.is_deleted == False
        )
    )

    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Incorrect login or password."
        )

    request.session.clear()
    request.session["user_id"] = user.user_id

    return {
        "message": "Авторизация прошла успешно",
        "user_id": user.user_id,
        "role": user.role
    }

@router.post("/logout")
def logout_user(request: Request):
    request.session.clear()

    return {
        "message": "Вы успешно вышли из аккаунта"
    }

@router.get("/me")
def get_profile(user: User = Depends(get_current_user)):
    return {
        "user_id": user.user_id,
        "name": user.name,
        "login": user.login,
        "class_num": user.class_num,
        "role": user.role
    }



