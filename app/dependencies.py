from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models import User



def get_current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="User is not authenticated."
        )

    user = db.scalar(
        select(User).where(
            User.user_id == user_id,
            User.is_deleted == False
        )
    )

    if user is None:
        request.session.clear()
        raise HTTPException(
            status_code=401,
            detail="User not found."
        )

    return user

def check_admin_rights(user: User = Depends(get_current_user)):
    if user.role !=  "admin":
        raise HTTPException(
            status_code=403,
            datail = "Admin rights is not on."
        )
    return user

def require_student(user: User = Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(
            status_code=403,
            detail = "Student rights is not on."
        )

    return user