from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        message = "Необходимо авторизоваться."

    elif exc.status_code == 403:
        message = "Недостаточно прав доступа."

    else:
        message = exc.detail

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": message,
            "detail": exc.detail
        },
        headers=exc.headers
    )