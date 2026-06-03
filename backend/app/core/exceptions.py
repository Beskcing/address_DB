from fastapi import HTTPException
from fastapi.responses import JSONResponse
from fastapi import Request
from fastapi.exceptions import RequestValidationError


class AppException(HTTPException):
    """自定义业务异常基类"""
    def __init__(self, code: int = -1, message: str = "服务器内部错误", status_code: int = 200):
        super().__init__(status_code=status_code, detail={"code": code, "message": message, "data": None})


class UnauthorizedException(AppException):
    def __init__(self, message: str = "未登录或Token已过期"):
        super().__init__(code=401, message=message, status_code=401)


class ForbiddenException(AppException):
    def __init__(self, message: str = "权限不足"):
        super().__init__(code=403, message=message, status_code=403)


class NotFoundException(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=404, message=message, status_code=404)


class BusinessException(AppException):
    def __init__(self, message: str = "业务处理失败", code: int = -1):
        super().__init__(code=code, message=message, status_code=200)


async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    if isinstance(exc, AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.detail["code"], "message": exc.detail["message"], "data": None}
        )
    if isinstance(exc, RequestValidationError):
        errors = exc.errors()
        first_error = errors[0] if errors else {}
        msg = first_error.get("msg", "参数校验失败")
        return JSONResponse(
            status_code=422,
            content={"code": 422, "message": msg, "data": None}
        )
    # 未捕获异常
    return JSONResponse(
        status_code=500,
        content={"code": -1, "message": "服务器内部错误", "data": None}
    )
