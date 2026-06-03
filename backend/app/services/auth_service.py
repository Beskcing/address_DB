from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse
from app.core.security import verify_password, create_access_token, hash_password
from app.core.exceptions import UnauthorizedException, BusinessException
from app.core.config import settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        result = await self.db.execute(
            select(User).where(User.username == request.username, User.is_active == 1)
        )
        user = result.scalar_one_or_none()
        if not user or not verify_password(request.password, user.hashed_password):
            raise UnauthorizedException("用户名或密码错误")

        token = create_access_token(data={"sub": user.username, "role": user.role})
        return LoginResponse(
            access_token=token,
            username=user.username,
            role=user.role,
        )

    async def register(self, request: RegisterRequest) -> RegisterResponse:
        """注册新用户（默认角色为 user）"""
        # 检查用户名是否已存在
        result = await self.db.execute(
            select(User).where(User.username == request.username)
        )
        if result.scalar_one_or_none():
            raise BusinessException("用户名已存在")

        user = User(
            username=request.username,
            hashed_password=hash_password(request.password),
            role="user",
        )
        self.db.add(user)
        await self.db.flush()
        return RegisterResponse(id=user.id, username=user.username, role=user.role)

    async def init_default_admin(self):
        """初始化默认管理员账号"""
        result = await self.db.execute(
            select(User).where(User.username == settings.DEFAULT_ADMIN_USERNAME)
        )
        if result.scalar_one_or_none():
            return  # 已存在则不重复创建
        user = User(
            username=settings.DEFAULT_ADMIN_USERNAME,
            hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            role="admin",
        )
        self.db.add(user)
