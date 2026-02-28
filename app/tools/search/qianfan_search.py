"""
百度千帆AI搜索工具 - 百度搜索能力接入
文档：https://cloud.baidu.com/doc/qianfan-api/s/Wmbq4z7e5
"""
import asyncio
import httpx
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.tools.search.engines import BaseSearchTool

logger = get_logger(__name__)


class QianfanBaiduSearchTool(BaseSearchTool):
    """
    百度千帆AI搜索工具
    使用百度千帆平台的百度搜索能力，更适合中文企业信息搜索
    """
    
    def __init__(self):
        super().__init__("qianfan_baidu")
        self.api_key = settings.QIANFAN_API_KEY
        self.enabled = bool(self.api_key)
        self.base_url = "https://qianfan.baidubce.com/v2/ai_search"
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        使用百度千帆进行搜索
        
        Args:
            query: 搜索查询
            max_results: 最大结果数（实际由API返回数量决定）
        """
        if not self.enabled:
            logger.warning("Qianfan Baidu search not enabled")
            return []
        
        url = f"{self.base_url}/web_search"
        
        # 构建请求体
        payload = {
            "messages": [
                {
                    "content": query,
                    "role": "user"
                }
            ],
            "search_source": "baidu_search_v2",
            "resource_type_filter": [
                {
                    "type": "web",
                    "top_k": min(max_results, 20)  # 网页最多20条
                }
            ]
        }
        
        # 可选添加企业信息相关的站点过滤
        if kwargs.get("enterprise_search", False):
            # 优先搜索企业信息平台
            payload["search_filter"] = {
                "match": {
                    "site": [
                        "aiqicha.baidu.com",
                        "qcc.com",
                        "tianyancha.com",
                        "qixin.com",
                        "baike.baidu.com"
                    ]
                }
            }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 指数退避重试配置
        max_retries = 3
        base_delay = 1.0  # 基础延迟1秒
        
        for attempt in range(max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(url, json=payload, headers=headers)
                    
                    # 处理429限流错误
                    if response.status_code == 429:
                        if attempt < max_retries:
                            delay = base_delay * (2 ** attempt)  # 指数退避: 1s, 2s, 4s
                            logger.warning(
                                "qianfan_rate_limited_retrying",
                                query=query,
                                attempt=attempt + 1,
                                max_retries=max_retries,
                                delay=delay
                            )
                            await asyncio.sleep(delay)
                            continue
                        else:
                            logger.error(
                                "qianfan_rate_limited_max_retries",
                                query=query,
                                attempts=max_retries + 1
                            )
                            return []
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    # 解析返回结果
                    results = []
                    references = data.get("references", [])
                    
                    for ref in references:
                        result = {
                            "title": ref.get("title", ""),
                            "url": ref.get("url", ""),
                            "content": ref.get("content") or ref.get("snippet", ""),
                            "snippet": ref.get("snippet", ""),
                            "source": "qianfan_baidu",
                            "date": ref.get("date", ""),
                            "type": ref.get("type", "web"),
                            "icon": ref.get("icon"),
                            "website": ref.get("website"),
                            "score": 1.0
                        }
                        results.append(result)
                    
                    logger.info(
                        "qianfan_baidu_search_completed",
                        query=query,
                        result_count=len(results)
                    )
                    return results
                    
            except httpx.HTTPStatusError as e:
                # 非429错误，直接返回
                if e.response.status_code != 429:
                    logger.error(
                        "qianfan_baidu_search_http_error",
                        query=query,
                        status_code=e.response.status_code,
                        error=str(e)
                    )
                    return []
                # 429错误且已到最大重试次数
                if attempt >= max_retries:
                    logger.error(
                        "qianfan_rate_limited_final",
                        query=query,
                        status_code=e.response.status_code,
                        error=str(e)
                    )
                    return []
                # 其他429情况已在上面处理
                    
            except Exception as e:
                logger.error("qianfan_baidu_search_failed", query=query, error=str(e))
                return []

class QianfanBaiduSearchTool_v2(QianfanBaiduSearchTool):
    """
    百度千帆AI搜索工具 - 高性能版
    使用lite版本，时延更低，适合快速搜索
    """
    
    def __init__(self):
        super().__init__()
        self.name = "qianfan_baidu_lite"
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """使用高性能版搜索"""
        if not self.enabled:
            return []
        
        url = f"{self.base_url}/web_search"
        
        payload = {
            "messages": [
                {
                    "content": query,
                    "role": "user"
                }
            ],
            "search_source": "baidu_search_v2",
            "edition": "lite",  # 使用高性能版
            "resource_type_filter": [
                {
                    "type": "web",
                    "top_k": min(max_results, 20)
                }
            ]
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                
                results = []
                for ref in data.get("references", []):
                    result = {
                        "title": ref.get("title", ""),
                        "url": ref.get("url", ""),
                        "content": ref.get("content") or ref.get("snippet", ""),
                        "snippet": ref.get("snippet", ""),
                        "source": "qianfan_baidu_lite",
                        "date": ref.get("date", ""),
                        "type": ref.get("type", "web"),
                        "score": 0.9  # lite版本略低权重
                    }
                    results.append(result)
                
                logger.info(
                    "qianfan_baidu_lite_search_completed",
                    query=query,
                    result_count=len(results)
                )
                return results
                
        except Exception as e:
            logger.error("qianfan_baidu_lite_search_failed", query=query, error=str(e))
            return []
