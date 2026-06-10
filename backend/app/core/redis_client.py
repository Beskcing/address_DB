import json
import logging
from typing import Optional, Any
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis 客户端，支持降级可用"""

    def __init__(self):
        self._client: Optional[aioredis.Redis] = None
        self._available = False

    async def init(self):
        try:
            self._client = aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            await self._client.ping()
            self._available = True
            logger.info("Redis 连接成功")
        except Exception as e:
            self._available = False
            logger.warning(f"Redis 连接失败，进入降级模式: {e}")

    async def close(self):
        if self._client:
            await self._client.close()

    @property
    def is_available(self) -> bool:
        return self._available

    async def get(self, key: str) -> Optional[str]:
        if not self._available:
            return None
        try:
            return await self._client.get(key)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis get 失败: {e}")
            return None

    async def set(self, key: str, value: Any, ex: int = 3600):
        if not self._available:
            return
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            await self._client.set(key, value, ex=ex)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis set 失败: {e}")

    async def delete(self, key: str):
        if not self._available:
            return
        try:
            await self._client.delete(key)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis delete 失败: {e}")


redis_client = RedisClient()
