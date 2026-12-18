import os

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException

from app.exceptions import http_exception_handler
from app.routers import auth, courses, students, admin

load_dotenv()

app = FastAPI(title="Online School")

app.add_exception_handler(
    HTTPException,
    http_exception_handler
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SECRET_KEY"],
    max_age=60 * 60 * 24 * 7,
    same_site="lax"
)

app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(admin.router)


@app.get("/")
def index():
    return {"message": "Online School"}