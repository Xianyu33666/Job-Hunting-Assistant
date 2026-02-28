"""
代理池模块
提供代理轮换、验证和自动选择功能
"""
import random
import asyncio
import httpx
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Proxy:
    """代理配置"""
    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    protocol: str = "http"  # http, https, socks5

    @property
    def url(self) -> str:
        """获取代理 URL"""
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "username": self.username,
            "password": self.password,
            "protocol": self.protocol,
            "url": self.url
        }


class ProxyPool:
    """代理池管理器"""

    def __init__(self):
        self._proxies: List[Proxy] = []
        self._available_proxies: List[Proxy] = []
        self._failed_proxies: Dict[str, int] = {}  # 记录失败次数
        self._current_index = 0
        self._enabled = False

    def add_proxy(self, proxy: Proxy) -> None:
        """添加代理到池中"""
        self._proxies.append(proxy)
        self._available_proxies.append(proxy)
        logger.info("proxy_added", host=proxy.host, port=proxy.port)

    def add_proxies_from_config(self, proxies_config: List[Dict[str, Any]]) -> None:
        """从配置添加代理"""
        for config in proxies_config:
            proxy = Proxy(
                host=config.get("host", ""),
                port=config.get("port", 0),
                username=config.get("username"),
                password=config.get("password"),
                protocol=config.get("protocol", "http")
            )
            if proxy.host and proxy.port:
                self.add_proxy(proxy)

    def enable(self) -> None:
        """启用代理池"""
        if self._proxies:
            self._enabled = True
            logger.info("proxy_pool_enabled", proxy_count=len(self._proxies))

    def disable(self) -> None:
        """禁用代理池"""
        self._enabled = False
        logger.info("proxy_pool_disabled")

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    @property
    def proxy_count(self) -> int:
        return len(self._available_proxies)

    def get_random_proxy(self) -> Optional[Proxy]:
        """随机获取一个代理"""
        if not self._available_proxies:
            return None
        return random.choice(self._available_proxies)

    def get_next_proxy(self) -> Optional[Proxy]:
        """轮换获取代理"""
        if not self._available_proxies:
            return None

        proxy = self._available_proxies[self._current_index]
        self._current_index = (self._current_index + 1) % len(self._available_proxies)
        return proxy

    async def validate_proxy(self, proxy: Proxy, test_url: str = "https://www.baidu.com") -> bool:
        """验证代理是否可用"""
        try:
            # 设置较短的超时
            timeout = httpx.Timeout(10.0, connect=5.0)

            # 根据协议选择合适的代理配置
            proxies = {}
            if proxy.protocol == "socks5":
                proxies = {
                    "http://": proxy.url,
                    "https://": proxy.url
                }
            else:
                proxies = {
                    "http://": proxy.url,
                    "https://": proxy.url
                }

            async with httpx.AsyncClient(proxies=proxies, timeout=timeout, follow_redirects=True) as client:
                response = await client.get(test_url)
                if response.status_code == 200:
                    logger.info("proxy_validated", host=proxy.host, port=proxy.port)
                    return True
                return False

        except Exception as e:
            logger.warning("proxy_validation_failed", host=proxy.host, port=proxy.port, error=str(e))
            return False

    async def validate_all_proxies(self, test_url: str = "https://www.baidu.com") -> int:
        """验证所有代理，返回可用代理数量"""
        valid_proxies = []

        # 最多并发验证 5 个代理
        semaphore = asyncio.Semaphore(5)

        async def validate_with_semaphore(proxy: Proxy):
            async with semaphore:
                is_valid = await self.validate_proxy(proxy, test_url)
                return proxy if is_valid else None

        results = await asyncio.gather(
            *[validate_with_semaphore(p) for p in self._proxies],
            return_exceptions=True
        )

        for result in results:
            if isinstance(result, Proxy):
                valid_proxies.append(result)

        self._available_proxies = valid_proxies
        logger.info("proxy_validation_completed", valid_count=len(valid_proxies), total_count=len(self._proxies))
        return len(valid_proxies)

    def mark_proxy_failed(self, proxy: Proxy) -> None:
        """标记代理失败"""
        key = f"{proxy.host}:{proxy.port}"
        self._failed_proxies[key] = self._failed_proxies.get(key, 0) + 1

        # 如果失败次数超过阈值，移除代理
        if self._failed_proxies[key] >= 3:
            self._available_proxies = [p for p in self._available_proxies
                                       if not (p.host == proxy.host and p.port == proxy.port)]
            logger.warning("proxy_removed_too_many_failures", host=proxy.host, port=proxy.port)

    def mark_proxy_success(self, proxy: Proxy) -> None:
        """标记代理成功，重置失败计数"""
        key = f"{proxy.host}:{proxy.port}"
        if key in self._failed_proxies:
            del self._failed_proxies[key]

    def get_httpx_proxies(self) -> Optional[Dict[str, str]]:
        """获取 httpx 格式的代理配置"""
        if not self._enabled or not self._available_proxies:
            return None

        proxy = self.get_random_proxy()
        if not proxy:
            return None

        return {
            "http://": proxy.url,
            "https://": proxy.url
        }


# 全局代理池实例
proxy_pool = ProxyPool()


def init_proxy_pool_from_env() -> None:
    """从环境变量初始化代理池"""
    import os

    # 从环境变量读取代理配置
    proxies_str = os.getenv("HTTP_PROXIES", "")
    if not proxies_str:
        # 也支持单个代理
        proxy_host = os.getenv("HTTP_PROXY_HOST", "")
        proxy_port = os.getenv("HTTP_PROXY_PORT", "")
        if proxy_host and proxy_port:
            proxy = Proxy(
                host=proxy_host,
                port=int(proxy_port),
                username=os.getenv("HTTP_PROXY_USER"),
                password=os.getenv("HTTP_PROXY_PASS"),
                protocol=os.getenv("HTTP_PROXY_PROTOCOL", "http")
            )
            proxy_pool.add_proxy(proxy)
            proxy_pool.enable()
            logger.info("proxy_pool_initialized_from_env", host=proxy_host, port=proxy_port)
        return

    # 解析代理列表 (格式: host:port@user:pass,host:port@user:pass)
    try:
        for proxy_str in proxies_str.split(","):
            proxy_str = proxy_str.strip()
            if not proxy_str:
                continue

            # 解析格式: host:port 或 host:port@user:pass
            parts = proxy_str.split("@")
            host_port = parts[0].split(":")
            host = host_port[0]
            port = int(host_port[1]) if len(host_port) > 1 else 0

            username = password = None
            if len(parts) > 1:
                creds = parts[1].split(":")
                username = creds[0] if len(creds) > 0 else None
                password = creds[1] if len(creds) > 1 else None

            if host and port:
                proxy = Proxy(host=host, port=port, username=username, password=password)
                proxy_pool.add_proxy(proxy)

        if proxy_pool.proxy_count > 0:
            proxy_pool.enable()
            logger.info("proxy_pool_initialized", count=proxy_pool.proxy_count)
    except Exception as e:
        logger.error("proxy_pool_init_failed", error=str(e))
