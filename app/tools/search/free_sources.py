"""
免费的搜索和数据源工具
无需API密钥即可使用
"""
import asyncio
import json
from typing import Any, Dict, List, Optional

import httpx

from app.core.logging import get_logger

logger = get_logger(__name__)


class JinaAIReaderTool:
    """
    Jina AI Reader - 完全免费的网页内容提取
    官网: https://jina.ai/reader/
    """

    def __init__(self):
        self.name = "jina_reader"
        self.enabled = True  # 完全免费，无需API密钥
        self.base_url = "https://r.jina.ai"

    async def fetch_url(self, url: str, **kwargs) -> Dict[str, Any]:
        """
        使用 Jina AI 提取网页内容

        Args:
            url: 要提取的网页URL

        Returns:
            提取的内容
        """
        try:
            # Jina AI Reader 端点
            fetch_url = f"{self.base_url}/url/{url}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(fetch_url)
                response.raise_for_status()

                content = response.text

                logger.info(
                    "jina_fetch_success",
                    url=url,
                    content_length=len(content)
                )

                return {
                    "success": True,
                    "content": content,
                    "url": url,
                    "source": "jina_reader"
                }

        except Exception as e:
            logger.error("jina_fetch_failed", url=url, error=str(e))
            return {
                "success": False,
                "error": str(e),
                "url": url
            }

    async def fetch_multiple(self, urls: List[str], **kwargs) -> List[Dict[str, Any]]:
        """批量提取网页内容"""
        tasks = [self.fetch_url(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "error": str(result),
                    "url": urls[i]
                })
            else:
                processed_results.append(result)

        return processed_results


class WikipediaTool:
    """
    Wikipedia API - 免费的百科全书数据
    官网: https://www.mediawiki.org/wiki/API:Main_page
    """

    def __init__(self):
        self.name = "wikipedia"
        self.enabled = True  # 完全免费
        self.base_url = "https://en.wikipedia.org/w/api.php"

    async def search(self, query: str, limit: int = 10, **kwargs) -> List[Dict[str, Any]]:
        """
        搜索 Wikipedia

        Args:
            query: 搜索关键词
            limit: 返回结果数量
        """
        try:
            params = {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": limit,
                "format": "json",
                "origin": "*"
            }

            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("query", {}).get("search", []):
                    results.append({
                        "title": item.get("title", ""),
                        "url": f"https://en.wikipedia.org/wiki/{item.get('title', '').replace(' ', '_')}",
                        "content": item.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", ""),
                        "source": "wikipedia"
                    })

                logger.info(
                    "wikipedia_search_completed",
                    query=query,
                    result_count=len(results)
                )
                return results

        except Exception as e:
            logger.error("wikipedia_search_failed", query=query, error=str(e))
            return []

    async def get_article(self, title: str, **kwargs) -> Dict[str, Any]:
        """获取 Wikipedia 文章内容"""
        try:
            params = {
                "action": "query",
                "titles": title,
                "prop": "extracts|info",
                "exintro": True,
                "explaintext": True,
                "format": "json",
                "origin": "*",
                "inprop": "url"
            }

            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()

                pages = data.get("query", {}).get("pages", {})
                for page_id, page_data in pages.items():
                    if page_id != "-1":
                        return {
                            "success": True,
                            "title": page_data.get("title", ""),
                            "content": page_data.get("extract", ""),
                            "url": page_data.get("fullurl", ""),
                            "source": "wikipedia"
                        }

                return {
                    "success": False,
                    "error": "Article not found"
                }

        except Exception as e:
            logger.error("wikipedia_get_article_failed", title=title, error=str(e))
            return {
                "success": False,
                "error": str(e)
            }


class GitHubTool:
    """
    GitHub API - 查找企业/公司的开源项目
    官网: https://docs.github.com/en/rest
    """

    def __init__(self):
        self.name = "github"
        self.enabled = True  # 免费，但有速率限制
        self.base_url = "https://api.github.com"
        self.rate_limit_remaining = None

    async def search_repositories(self, query: str, limit: int = 10, **kwargs) -> List[Dict[str, Any]]:
        """
        搜索 GitHub 仓库

        Args:
            query: 搜索关键词（通常是公司名称）
            limit: 返回结果数量
        """
        try:
            headers = {
                "Accept": "application/vnd.github.v3+json"
            }

            # 搜索仓库
            search_url = f"{self.base_url}/search/repositories"
            params = {
                "q": f"{query} company",
                "sort": "stars",
                "per_page": limit
            }

            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(search_url, headers=headers, params=params)

                # 检查速率限制
                self.rate_limit_remaining = response.headers.get("X-RateLimit-Remaining")

                if response.status_code == 403 and self.rate_limit_remaining == "0":
                    logger.warning("github_rate_limit_exceeded")
                    return []

                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("items", []):
                    results.append({
                        "title": item.get("name", ""),
                        "url": item.get("html_url", ""),
                        "content": f"⭐ {item.get('stargazers_count', 0)} stars | {item.get('description', 'No description')}",
                        "source": "github"
                    })

                logger.info(
                    "github_search_completed",
                    query=query,
                    result_count=len(results)
                )
                return results

        except Exception as e:
            logger.error("github_search_failed", query=query, error=str(e))
            return []


class BingSearchTool:
    """
    Bing Web Search API 免费版本
    注意：有免费额度限制
    """

    def __init__(self):
        self.name = "bing"
        self.enabled = False  # 默认关闭，需要API key
        self.api_key = None
        self.base_url = "https://api.bing.microsoft.com/v7.0/search"

    def set_api_key(self, api_key: str):
        """设置 API Key"""
        self.api_key = api_key
        self.enabled = bool(api_key)

    async def search(self, query: str, limit: int = 10, **kwargs) -> List[Dict[str, Any]]:
        """Bing 搜索"""
        if not self.enabled or not self.api_key:
            return []

        try:
            headers = {
                "Ocp-Apim-Subscription-Key": self.api_key
            }
            params = {
                "q": query,
                "count": limit,
                "mkt": "zh-CN"
            }

            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    self.base_url,
                    headers=headers,
                    params=params
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("webPages", {}).get("value", []):
                    results.append({
                        "title": item.get("name", ""),
                        "url": item.get("url", ""),
                        "content": item.get("snippet", ""),
                        "source": "bing"
                    })

                return results

        except Exception as e:
            logger.error("bing_search_failed", query=query, error=str(e))
            return []


class FreeSearchOrchestrator:
    """
    免费搜索编排器 - 聚合所有免费搜索源
    """

    def __init__(self):
        self.tools = [
            JinaAIReaderTool(),
            WikipediaTool(),
            GitHubTool(),
        ]
        logger.info(f"Free search orchestrator initialized with {len(self.tools)} tools")

    async def search_company(self, company_name: str) -> Dict[str, Any]:
        """
        使用多个免费源搜索公司信息

        Args:
            company_name: 公司名称

        Returns:
            聚合的搜索结果
        """
        all_results = []

        # 1. Wikipedia 搜索
        wiki_tool = WikipediaTool()
        wiki_results = await wiki_tool.search(company_name)
        all_results.extend(wiki_results)

        # 2. GitHub 搜索
        github_tool = GitHubTool()
        github_results = await github_tool.search_repositories(company_name)
        all_results.extend(github_results)

        # 3. 通用网页搜索（使用 Jina Reader）
        jina_tool = JinaAIReaderTool()

        # 尝试抓取公司官网
        website_urls = [
            f"https://www.{company_name}.com",
            f"https://{company_name}.com",
        ]

        for url in website_urls:
            jina_result = await jina_tool.fetch_url(url)
            if jina_result.get("success"):
                all_results.append({
                    "title": f"官网: {url}",
                    "url": url,
                    "content": jina_result.get("content", "")[:500],
                    "source": "jina_reader"
                })

        logger.info(
            "free_search_completed",
            company=company_name,
            total_results=len(all_results)
        )

        return {
            "success": True,
            "results": all_results,
            "source_count": len(all_results)
        }


# 全局实例
free_search_orchestrator = FreeSearchOrchestrator()
