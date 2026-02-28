"""
网络请求工具模块
提供代理支持、随机延迟、重试机制等功能
"""
import asyncio
import random
from typing import Optional, Dict, Any, Callable, TypeVar
import httpx

from app.core.logging import get_logger
from app.tools.proxy_pool import proxy_pool

logger = get_logger(__name__)

T = TypeVar('T')


class NetworkUtils:
    """网络请求工具类"""

    def __init__(self):
        self._default_timeout = 30.0
        self._default_retries = 3

    def get_client_config(self) -> Dict[str, Any]:
        """获取客户端配置（包含代理）"""
        config = {
            "timeout": httpx.Timeout(self._default_timeout, connect=10.0),
            "follow_redirects": True,
            "limits": httpx.Limits(max_connections=10, max_keepalive_connections=5),
            "headers": {
                "User-Agent": self._get_random_user_agent()
            }
        }

        # 添加代理支持
        proxies = proxy_pool.get_httpx_proxies()
        if proxies:
            config["proxies"] = proxies
            logger.info("using_proxy", proxy=proxies.get("http://", ""))

        return config

    def _get_random_user_agent(self) -> str:
        """获取随机 User-Agent"""
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        ]
        return random.choice(user_agents)

    async def request_with_retry(
        self,
        method: str,
        url: str,
        max_retries: int = 3,
        **kwargs
    ) -> httpx.Response:
        """带重试的请求"""
        config = self.get_client_config()

        # 合并用户传入的配置
        if "timeout" not in kwargs:
            kwargs["timeout"] = config["timeout"]
        if "follow_redirects" not in kwargs:
            kwargs["follow_redirects"] = config["follow_redirects"]
        if "proxies" not in kwargs and config.get("proxies"):
            kwargs["proxies"] = config["proxies"]
        if "headers" not in kwargs:
            kwargs["headers"] = config.get("headers", {})

        last_error = None
        current_proxy = None

        for attempt in range(max_retries):
            try:
                # 如果启用代理，每次尝试使用不同的代理
                if proxy_pool.is_enabled and config.get("proxies"):
                    kwargs["proxies"] = proxy_pool.get_httpx_proxies() or config["proxies"]

                async with httpx.AsyncClient(**kwargs) as client:
                    response = await client.request(method, url)

                    # 如果使用了代理，标记成功
                    if current_proxy:
                        proxy_pool.mark_proxy_success(current_proxy)

                    return response

            except httpx.ProxyError as e:
                last_error = e
                # 标记代理失败，尝试下一个
                if current_proxy:
                    proxy_pool.mark_proxy_failed(current_proxy)
                logger.warning(
                    "proxy_error_retrying",
                    url=url[:50],
                    attempt=attempt + 1,
                    error=str(e)
                )

            except Exception as e:
                last_error = e
                logger.warning(
                    "request_error_retrying",
                    url=url[:50],
                    attempt=attempt + 1,
                    error=str(e)
                )

            # 重试前等待随机时间
            if attempt < max_retries - 1:
                await asyncio.sleep(random.uniform(1, 3))

        raise last_error


async def random_delay(min_seconds: float = 0.5, max_seconds: float = 2.0) -> None:
    """随机延迟，模拟人类行为"""
    delay = random.uniform(min_seconds, max_seconds)
    await asyncio.sleep(delay)


async def adaptive_delay(
    base_delay: float = 1.0,
    success_count: int = 0,
    failure_count: int = 0
) -> float:
    """
    自适应延迟
    根据成功/失败次数动态调整延迟时间
    """
    # 成功越多，可以越快
    # 失败越多，需要越慢
    multiplier = 1.0 + (failure_count * 0.5) - (min(success_count, 10) * 0.05)
    multiplier = max(0.5, min(multiplier, 5.0))  # 限制范围

    delay = base_delay * multiplier * random.uniform(0.8, 1.2)
    await asyncio.sleep(delay)
    return delay


# 全局实例
network_utils = NetworkUtils()


async def create_proxied_client(**kwargs) -> httpx.AsyncClient:
    """创建带代理支持的 HTTP 客户端"""
    config = network_utils.get_client_config()

    # 合并配置
    for key, value in kwargs.items():
        if key == "proxies" and value:
            # 用户指定的代理优先
            config["proxies"] = value
        elif key not in config:
            config[key] = value

    return httpx.AsyncClient(**config)
