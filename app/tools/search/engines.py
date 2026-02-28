"""
搜索工具模块
"""
import asyncio
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseSearchTool:
    """搜索工具基类"""

    def __init__(self, name: str):
        self.name = name
        self.enabled = False
        self._client = None

    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端（带代理支持）"""
        if self._client is None or self._client.is_closed:
            from app.tools.network_utils import network_utils
            config = network_utils.get_client_config()
            self._client = httpx.AsyncClient(**config)
        return self._client

    async def _close_client(self):
        """关闭 HTTP 客户端"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def search(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """执行搜索"""
        raise NotImplementedError


class TavilySearchTool(BaseSearchTool):
    """Tavily AI搜索工具"""
    
    def __init__(self):
        super().__init__("tavily")
        self.api_key = settings.TAVILY_API_KEY
        self.enabled = bool(self.api_key)
        self.base_url = "https://api.tavily.com"
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        search_depth: str = "advanced",
        include_answer: bool = True,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        使用Tavily搜索
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            search_depth: 搜索深度 (basic/advanced)
            include_answer: 是否包含AI总结
        """
        if not self.enabled:
            logger.warning("Tavily search not enabled")
            return []
        
        url = f"{self.base_url}/search"
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": search_depth,
            "include_answer": include_answer,
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                
                # 处理432错误 (可能是限流或认证问题)
                if response.status_code == 432:
                    logger.error(
                        "tavily_api_432_error",
                        query=query,
                        status_code=432,
                        message="Tavily API返回432错误，可能是API密钥问题或请求频率限制"
                    )
                    return []
                
                response.raise_for_status()
                data = response.json()
                
                results = []
                for result in data.get("results", []):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "content": result.get("content", ""),
                        "score": result.get("score", 0),
                        "source": "tavily"
                    })
                
                # 如果有AI总结，添加到第一个结果
                if include_answer and data.get("answer"):
                    results.insert(0, {
                        "title": "AI总结",
                        "url": "",
                        "content": data["answer"],
                        "score": 1.0,
                        "source": "tavily_answer"
                    })
                
                logger.info(
                    "tavily_search_completed",
                    query=query,
                    result_count=len(results)
                )
                return results
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 432:
                logger.error(
                    "tavily_search_432_error",
                    query=query,
                    error="Tavily API返回432错误，请检查API密钥配置"
                )
            else:
                logger.error("tavily_search_http_error", query=query, status_code=e.response.status_code, error=str(e))
            return []
        except Exception as e:
            logger.error("tavily_search_failed", query=query, error=str(e))
            return []

class SerperSearchTool(BaseSearchTool):
    """Serper Google搜索工具"""
    
    def __init__(self):
        super().__init__("serper")
        self.api_key = settings.SERPER_API_KEY
        self.enabled = bool(self.api_key)
        self.base_url = "https://google.serper.dev"
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        gl: str = "cn",
        hl: str = "zh-cn",
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        使用Serper搜索
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            gl: 地理位置
            hl: 语言
        """
        if not self.enabled:
            logger.warning("Serper search not enabled")
            return []
        
        url = f"{self.base_url}/search"
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        payload = {
            "q": query,
            "num": max_results,
            "gl": gl,
            "hl": hl,
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                results = []
                
                # 处理普通搜索结果
                for result in data.get("organic", []):
                    results.append({
                        "title": result.get("title", ""),
                        "url": result.get("link", ""),
                        "content": result.get("snippet", ""),
                        "source": "serper"
                    })
                
                # 处理知识图谱
                if "knowledgeGraph" in data:
                    kg = data["knowledgeGraph"]
                    results.insert(0, {
                        "title": kg.get("title", ""),
                        "url": kg.get("website", ""),
                        "content": kg.get("description", ""),
                        "source": "serper_knowledge"
                    })
                
                logger.info(
                    "serper_search_completed",
                    query=query,
                    result_count=len(results)
                )
                return results
                
        except Exception as e:
            logger.error("serper_search_failed", query=query, error=str(e))
            return []


class DuckDuckGoSearchTool(BaseSearchTool):
    """DuckDuckGo搜索工具 - 免费无需API Key"""
    
    def __init__(self):
        super().__init__("duckduckgo")
        self.enabled = True  # 免费无需API Key，始终启用作为备用
        self._ddgs_available = None
    
    def _check_ddgs(self) -> bool:
        """检查DDGS是否可用"""
        if self._ddgs_available is not None:
            return self._ddgs_available
        try:
            from ddgs import DDGS
            self._ddgs_available = True
            return True
        except ImportError:
            # 回退到旧包名
            try:
                from duckduckgo_search import DDGS
                self._ddgs_available = True
                return True
            except ImportError:
                self._ddgs_available = False
                return False
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        region: str = "zh-cn",
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        使用DuckDuckGo搜索（免费无需API Key）
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            region: 地区（默认中国）
        """
        try:
            # 尝试导入DDGS（支持新旧包名）
            try:
                from ddgs import DDGS
            except ImportError:
                from duckduckgo_search import DDGS
            
            # 使用线程池执行同步的DDGS搜索，添加15秒超时
            def do_search():
                with DDGS() as ddgs:
                    results = []
                    for r in ddgs.text(query, region=region, max_results=max_results):
                        results.append({
                            "title": r.get("title", ""),
                            "url": r.get("href", ""),
                            "content": r.get("body", ""),
                            "source": "duckduckgo"
                        })
                    return results
            
            # 添加15秒超时防止无限等待
            results = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(None, do_search),
                timeout=15.0
            )
            
            logger.info(
                "duckduckgo_search_completed",
                query=query,
                result_count=len(results)
            )
            return results
        
        except asyncio.TimeoutError:
            logger.warning("duckduckgo_search_timeout", query=query, timeout=15.0)
            return []
        except ImportError as e:
            logger.error("duckduckgo_search_not_installed", 
                        error=str(e),
                        help="请运行: pip install ddgs")
            return []
        except Exception as e:
            logger.error("duckduckgo_search_failed", query=query, error=str(e))
            return []


class BingSearchTool(BaseSearchTool):
    """Bing搜索工具 (备用)"""
    
    def __init__(self):
        super().__init__("bing")
        self.enabled = False  # 需要API key
    
    async def search(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """Bing搜索实现"""
        # 实现Bing搜索逻辑
        return []


class SearchOrchestrator:
    """搜索编排器 - 协调多个搜索源

    搜索优先级:
    1. Tavily (高质量AI搜索，需要API Key)
    2. 百度千帆 (百度AI搜索，适合中文企业信息)
    3. Serper (Google搜索，需要API Key)
    4. DuckDuckGo (免费无需API Key，自动作为备用)
    5. 免费数据源: Jina Reader, Wikipedia, GitHub
    """

    def __init__(self):
        from app.tools.search.qianfan_search import QianfanBaiduSearchTool
        from app.tools.search.free_sources import (
            JinaAIReaderTool,
            WikipediaTool,
            GitHubTool,
            free_search_orchestrator
        )

        self.tools: List[BaseSearchTool] = [
            TavilySearchTool(),
            QianfanBaiduSearchTool(),  # 百度千帆搜索 - 适合中文企业信息
            SerperSearchTool(),
            DuckDuckGoSearchTool(),  # 免费备用
            BingSearchTool(),
        ]

        # 初始化免费搜索工具
        self.free_tools = {
            "jina": JinaAIReaderTool(),
            "wikipedia": WikipediaTool(),
            "github": GitHubTool(),
        }
        self.free_orchestrator = free_search_orchestrator

        self.enabled_tools = [t for t in self.tools if t.enabled]

        # 记录启用的工具
        enabled_names = [t.name for t in self.enabled_tools]
        logger.info(f"Search orchestrator initialized with {len(self.enabled_tools)} tools: {enabled_names}")
        logger.info(f"Free search tools available: {list(self.free_tools.keys())}")

        # 检查启用的工具类型
        has_baidu = any("qianfan" in t.name for t in self.enabled_tools)
        has_advanced = any(t.name in ["tavily", "serper"] for t in self.enabled_tools)

        if has_baidu:
            logger.info("Baidu Qianfan search enabled - optimized for Chinese enterprise search")
        elif not has_advanced:
            logger.info("Using DuckDuckGo as fallback search (free, no API key required)")
    
    async def search(
        self,
        query: str,
        max_results: int = 15,  # 增加默认搜索结果数量
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        并行使用多个搜索源
        
        Args:
            query: 搜索查询
            max_results: 每个源的最大结果数
            
        Returns:
            合并后的搜索结果列表
        """
        if not self.enabled_tools:
            logger.error("No search tools enabled")
            return []
        
        # 并行执行所有搜索
        tasks = [
            tool.search(query, max_results=max_results, **kwargs)
            for tool in self.enabled_tools
        ]
        
        results_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 合并结果并去重
        all_results = []
        seen_urls = set()
        
        for results in results_list:
            if isinstance(results, Exception):
                logger.error(f"Search tool failed: {results}")
                continue
            
            for result in results:
                url = result.get("url", "")
                if url and url in seen_urls:
                    continue
                if url:
                    seen_urls.add(url)
                all_results.append(result)
        
        logger.info(
            "search_orchestrator_completed",
            query=query,
            total_results=len(all_results)
        )
        return all_results
    
    async def search_company_info(
        self,
        company_name: str,
        search_type: str = "general"
    ) -> List[Dict[str, Any]]:
        """
        搜索企业信息
        
        Args:
            company_name: 企业名称
            search_type: 搜索类型 (general/reviews/salary/news/risks)
        """
        # 对于评价和薪资数据，使用社交平台搜索（社交平台搜索已经包含常规搜索）
        if search_type in ["reviews", "salary"]:
            try:
                from app.tools.search.social_platforms import social_search_tool

                if search_type == "reviews":
                    results = await social_search_tool.search_company_reviews(
                        company_name, max_results=15
                    )
                else:  # salary
                    results = await social_search_tool.search_company_salary(
                        company_name, max_results=15
                    )

                # 直接返回社交平台搜索结果（已经包含多源搜索）
                return results[:20]

            except Exception as e:
                logger.warning("social_search_failed", error=str(e), search_type=search_type)
                # 如果社交平台搜索失败，回退到常规搜索
                pass
        
        # 常规搜索 - 增加更多查询以获取更多数据
        query_templates = {
            "general": [
                f"{company_name} 公司介绍 官网",
                f"{company_name} 企业简介 业务范围",
                f"{company_name} 工商信息 注册资本",
                f"{company_name} 发展历程 创始人",
            ],
            "reviews": [
                f"{company_name} 员工评价 工作体验",
                f"{company_name} 面试 招聘",
                f"{company_name} 职场 氛围 管理",
                f"{company_name} 加班 福利 待遇",
            ],
            "salary": [
                f"{company_name} 薪资待遇 工资水平",
                f"{company_name} 薪酬 收入 年薪",
                f"{company_name} 面试题 面试经验",
            ],
            "news": [
                f"{company_name} 最新新闻 动态",
                f"{company_name} 融资 上市 收购",
                f"{company_name} 产品 发布 合作",
            ],
            "risks": [
                f"{company_name} 劳务纠纷 法律诉讼",
                f"{company_name} 风险 负面 投诉",
                f"{company_name} 劳动仲裁 裁判文书",
            ],
        }

        queries = query_templates.get(search_type, query_templates["general"])
        if isinstance(queries, str):
            queries = [queries]

        # 并行执行多个搜索查询
        async def search_with_limit(query: str) -> List[Dict[str, Any]]:
            """搜索单个查询，带超时保护"""
            try:
                return await self.search(query, max_results=10)
            except Exception as e:
                logger.warning(f"Query search failed: {query}, error: {e}")
                return []

        # 使用asyncio.gather并行执行所有查询
        results_list = await asyncio.gather(
            *[search_with_limit(q) for q in queries],
            return_exceptions=True
        )

        # 合并结果
        all_results = []
        for results in results_list:
            if isinstance(results, Exception):
                logger.warning(f"Search query failed: {results}")
                continue
            if isinstance(results, list):
                all_results.extend(results)

        # 去重
        seen_urls = set()
        unique_results = []
        for r in all_results:
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(r)
            elif not url:
                unique_results.append(r)

        # 如果常规搜索结果较少，使用免费工具补充
        if len(unique_results) < 10 and search_type == "general":
            try:
                free_results = await self.free_orchestrator.search_company(company_name)
                if free_results.get("success"):
                    free_data = free_results.get("results", [])
                    # 合并免费结果
                    for r in free_data:
                        url = r.get("url", "")
                        if url and url not in seen_urls:
                            seen_urls.add(url)
                            unique_results.append(r)
            except Exception as e:
                logger.warning("free_search_failed", error=str(e))

        return unique_results[:30]  # 最多返回30条结果


# 全局搜索编排器实例
search_orchestrator = SearchOrchestrator()
