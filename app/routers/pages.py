from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models import User

router = APIRouter(tags=["Pages"])

templates = Jinja2Templates(directory="app/templates")



def get_optional_user(
        request: Request,
        db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if user_id is None:
        return None

    user = db.scalar(
        select(User).where(
            User.user_id == user_id,
            User.is_deleted == False
        )
    )

    if user is None:
        request.session.clear()

    return user


@router.get("/", response_class=HTMLResponse)
def index(
        request: Request,
        user=Depends(get_optional_user)
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "Главная",
            "user": user,
            "catalog": False
        }
    )


@router.get("/catalog", response_class=HTMLResponse)
def catalog_page(
        request: Request,
        user=Depends(get_optional_user)
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "Каталог курсов",
            "user": user,
            "catalog": True
        }
    )


@router.get("/catalog/{course_id}", response_class=HTMLResponse)
def course_page(
        request: Request,
        course_id: int,
        user=Depends(get_optional_user)
):
    return templates.TemplateResponse(
        request=request,
        name="course.html",
        context={
            "title": "Информация о курсе",
            "user": user,
            "course_id": course_id
        }
    )


@router.get("/register", response_class=HTMLResponse)
def register_page(
        request: Request,
        user=Depends(get_optional_user)
):
    if user is not None:
        if user.role == "admin":
            return RedirectResponse("/manage", status_code=303)

        return RedirectResponse("/account", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "title": "Регистрация",
            "user": user
        }
    )


@router.get("/login", response_class=HTMLResponse)
def login_page(
        request: Request,
        user=Depends(get_optional_user)
):
    if user is not None:
        if user.role == "admin":
            return RedirectResponse("/manage", status_code=303)

        return RedirectResponse("/account", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "title": "Вход",
            "user": user
        }
    )


@router.get("/account", response_class=HTMLResponse)
def account_page(
        request: Request,
        user=Depends(get_optional_user)
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    if user.role == "admin":
        return RedirectResponse("/manage", status_code=303)

    if user.role != "student":
        return RedirectResponse("/", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="account.html",
        context={
            "title": "Личный кабинет",
            "user": user
        }
    )

@router.get("/manage", response_class=HTMLResponse)
def manage_page(
        request: Request,
        user=Depends(get_optional_user)
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    if user.role != "admin":
        return RedirectResponse("/account", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="manage.html",
        context={
            "title": "Панель администратора",
            "user": user
        }
    )






















