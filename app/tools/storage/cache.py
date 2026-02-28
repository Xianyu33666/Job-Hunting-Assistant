"""
缓存工具 - Redis缓存管理
"""
import json
from typing import Any, Optional

import redis.asyncio as redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        self._redis: Optional[redis.Redis] = None
        self._enabled = True
    
    async def initialize(self):
        """初始化Redis连接"""
        try:
            self._redis = await redis.from_url(
                settings.REDIS_URL,
                db=settings.REDIS_DB,
                decode_responses=True
            )
            await self._redis.ping()
            logger.info("cache_manager_initialized")
        except Exception as e:
            logger.error("cache_initialization_failed", error=str(e))
            self._enabled = False
    
    async def close(self):
        """关闭连接"""
        if self._redis:
            await self._redis.close()
    
    def _make_key(self, key: str) -> str:
        """生成缓存键"""
        return f"jobhunt:{key}"
    
    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值或None
        """
        if not self._enabled or not self._redis:
            return None
        
        try:
            value = await self._redis.get(self._make_key(key))
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("cache_get_failed", key=key, error=str(e))
            return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = None
    ) -> bool:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒），默认使用配置值
            
        Returns:
            是否成功
        """
        if not self._enabled or not self._redis:
            return False
        
        try:
            ttl = ttl or settings.CACHE_TTL_SECONDS
            await self._redis.setex(
                self._make_key(key),
                ttl,
                json.dumps(value, default=str)
            )
            return True
        except Exception as e:
            logger.error("cache_set_failed", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """删除缓存"""
        if not self._enabled or not self._redis:
            return False
        
        try:
            await self._redis.delete(self._make_key(key))
            return True
        except Exception as e:
            logger.error("cache_delete_failed", key=key, error=str(e))
            return False
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        if not self._enabled or not self._redis:
            return False
        
        try:
            return await self._redis.exists(self._make_key(key)) > 0
        except Exception as e:
            logger.error("cache_exists_failed", key=key, error=str(e))
            return False


class CacheKeys:
    """缓存键生成器"""
    
    @staticmethod
    def company_search(company_name: str, search_types: str) -> str:
        """企业搜索结果缓存键"""
        normalized = company_name.lower().replace(" ", "")
        return f"search:{normalized}:{search_types}"
    
    @staticmethod
    def search_result(task_id: str) -> str:
        """搜索任务结果缓存键"""
        return f"task:{task_id}"
    
    @staticmethod
    def report(report_id: str) -> str:
        """报告缓存键"""
        return f"report:{report_id}"
    
    @staticmethod
    def web_page(url: str) -> str:
        """网页内容缓存键"""
        import hashlib
        url_hash = hashlib.md5(url.encode()).hexdigest()[:16]
        return f"webpage:{url_hash}"


# 全局缓存管理器实例
cache_manager = CacheManager()
