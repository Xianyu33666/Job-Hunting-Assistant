"""
增强搜索服务 - 深度网页内容抓取与整理

功能：
1. 异步多搜索源搜索（百度、搜狗、Bing、DuckDuckGo等）
2. 使用 browser-use 点击进入前5个链接并提取页面内容
3. 使用 LLM 对每个页面进行信息提取和整理
4. 使用 LLM 合并所有信息生成完整报告
"""
import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from app.core.logging import get_logger
from app.services.llm.factory import llm_factory

logger = get_logger(__name__)


# ============================================================
# LLM 提示词模板
# ============================================================

PAGE_EXTRACTION_PROMPT = """你是一个专业的企业信息提取助手。请从以下网页内容中提取关于「{company_name}」的关键信息。

## 任务要求
1. 仔细阅读网页内容，提取所有与企业相关的信息
2. 如果页面内容与目标企业无关或无法访问，返回空对象
3. 只提取页面中明确存在的信息，不要猜测

## 需要提取的信息字段
- company_name: 企业名称（如有别名或简称也标注）
- introduction: 企业简介/介绍（100-300字）
- industry: 所在行业
- products: 主要产品/服务
- founding_date: 成立时间
- registered_capital: 注册资本
- legal_person: 法定代表人
- address: 地址
- employees: 员工规模
- revenue: 营收情况
- valuation: 估值（如有）
- financing: 融资情况（如有）
- business_status: 经营状态
- highlights: 企业亮点/优势（列表）
- risks: 风险/负面信息（如有）
- source_url: 来源URL
- source_type: 来源类型（官网/新闻/招聘/百科/论坛等）

## 输出格式
请以JSON格式返回提取的信息：
```json
{{
    "company_name": "xxx",
    "introduction": "xxx",
    "industry": "xxx",
    "products": "xxx",
    "founding_date": "xxx",
    "registered_capital": "xxx",
    "legal_person": "xxx",
    "address": "xxx",
    "employees": "xxx",
    "revenue": "xxx",
    "valuation": "xxx",
    "financing": "xxx",
    "business_status": "xxx",
    "highlights": [],
    "risks": [],
    "source_url": "xxx",
    "source_type": "xxx"
}}
```

如果某项信息无法确定，设置为null。

## 网页内容
---
{page_content}
---
"""

MERGE_PROMPT = """你是一个专业的企业信息整合专家。请将多个来源的企业信息整合成一份完整、准确的企业报告。

## 目标企业
{company_name}

## 任务要求
1. 综合所有来源的信息，去除矛盾和重复
2. 优先信任权威来源（官网、百科、官方财报）
3. 对于不一致的信息，标注数据来源
4. 补充各来源中缺失的信息
5. 识别并整理风险/负面信息

## 信息来源
{sources_info}

## 输出格式
请以JSON格式返回整合后的企业信息：
```json
{{
    "company_name": "企业全称",
    "short_name": "简称/别名",
    "introduction": "企业简介（200-500字）",
    "industry": "所属行业",
    "sub_industry": "子行业",
    "products_services": "主要产品/服务",
    "founding_date": "成立时间",
    "registered_capital": "注册资本",
    "legal_person": "法定代表人",
    "address": "注册地址",
    "employees": "员工规模",
    "revenue": "年营收",
    "valuation": "估值",
    "financing_history": [
        {{"round": "轮次", "amount": "金额", "investors": "投资方", "date": "日期"}}
    ],
    "business_status": "经营状态",
    "highlights": ["亮点1", "亮点2"],
    "risks": ["风险1", "风险2"],
    "data_sources": ["来源1", "来源2"],
    "confidence": 0.85,
    "raw_info": {{}}
}}
```

## 注意事项
- confidence: 表示信息完整度和可信度 (0-1)
- raw_info: 保留各来源的原始信息摘要
- 所有字段使用中文
"""

SUMMARY_FOR_MERGE = """## 来源 {idx}: {source_type}
标题: {title}
URL: {url}
内容摘要:
{content}
"""


# ============================================================
# 数据类定义
# ============================================================

@dataclass
class ExtractedPageInfo:
    """从单个页面提取的信息"""
    url: str
    title: str
    source_type: str
    extracted_data: Dict[str, Any]
    raw_content: str
    success: bool
    error: Optional[str] = None


@dataclass
class EnhancedSearchResult:
    """增强搜索结果"""
    company_name: str
    merged_info: Dict[str, Any]
    sources: List[Dict[str, Any]]
    extracted_pages: List[ExtractedPageInfo]
    total_sources_count: int
    success: bool
    error: Optional[str] = None


# ============================================================
# 增强搜索服务类
# ============================================================

class EnhancedSearchService:
    """增强搜索服务"""

    def __init__(self):
        self.max_pages = 5  # 最多抓取5个页面
        self.page_timeout = 30  # 单页面超时时间（秒）
        self.search_timeout = 15  # 搜索超时时间（秒）

    async def search(
        self,
        company_name: str,
        custom_queries: Optional[List[str]] = None
    ) -> EnhancedSearchResult:
        """
        执行增强搜索

        Args:
            company_name: 企业名称
            custom_queries: 自定义搜索查询列表

        Returns:
            增强搜索结果
        """
        try:
            logger.info("enhanced_search_started", company=company_name)

            # Step 1: 多源异步搜索
            search_results = await self._multi_source_search(
                company_name,
                custom_queries
            )

            if not search_results:
                logger.warning("enhanced_search_no_results", company=company_name)
                return EnhancedSearchResult(
                    company_name=company_name,
                    merged_info={},
                    sources=[],
                    extracted_pages=[],
                    total_sources_count=0,
                    success=False,
                    error="未找到相关搜索结果"
                )

            # Step 2: 选择高质量URLs（去重、排序、限制数量）
            selected_urls = self._select_top_urls(search_results, limit=self.max_pages)
            logger.info(
                "enhanced_search_urls_selected",
                company=company_name,
                count=len(selected_urls)
            )

            # Step 3: 并行抓取页面内容
            extracted_pages = await self._extract_pages_parallel(
                company_name,
                selected_urls
            )

            # Step 4: 使用LLM整理每个页面的信息
            summarized_pages = await self._summarize_pages_parallel(
                company_name,
                extracted_pages
            )

            # Step 5: 使用LLM合并所有信息
            merged_info = await self._merge_info(
                company_name,
                summarized_pages
            )

            # 整理来源信息
            sources = [
                {
                    "url": p.url,
                    "title": p.title,
                    "source_type": p.source_type,
                    "success": p.success
                }
                for p in extracted_pages
            ]

            logger.info(
                "enhanced_search_completed",
                company=company_name,
                pages_extracted=len([p for p in extracted_pages if p.success]),
                sources_count=len(sources)
            )

            return EnhancedSearchResult(
                company_name=company_name,
                merged_info=merged_info,
                sources=sources,
                extracted_pages=summarized_pages,
                total_sources_count=len(search_results),
                success=True
            )

        except Exception as e:
            logger.error(
                "enhanced_search_failed",
                company=company_name,
                error=str(e)
            )
            return EnhancedSearchResult(
                company_name=company_name,
                merged_info={},
                sources=[],
                extracted_pages=[],
                total_sources_count=0,
                success=False,
                error=str(e)
            )

    async def _multi_source_search(
        self,
        company_name: str,
        custom_queries: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """多源异步搜索"""
        from app.tools.search.engines import search_orchestrator
        from app.tools.search.aggregator import search_aggregator

        # 构建搜索查询
        if custom_queries:
            queries = custom_queries
        else:
            queries = [
                f"{company_name} 公司介绍 官网",
                f"{company_name} 企业信息 工商",
                f"{company_name} 融资 发展历程",
            ]

        # 并行执行多个搜索
        tasks = []
        for query in queries:
            # 使用 search_orchestrator 进行多源搜索
            task = asyncio.wait_for(
                search_orchestrator.search(query, max_results=10),
                timeout=self.search_timeout
            )
            tasks.append(task)

        results_list = await asyncio.gather(*tasks, return_exceptions=True)

        # 合并所有搜索结果
        all_results = []
        for i, results in enumerate(results_list):
            if isinstance(results, Exception):
                logger.warning(f"Search query failed: {queries[i]}, {results}")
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

        return unique_results

    def _select_top_urls(
        self,
        search_results: List[Dict[str, Any]],
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """选择高质量的URLs"""
        # 优先来源权重
        source_priority = {
            "baike.baidu.com": 10,  # 百度百科
            "zh.wikipedia.org": 10,  # 维基百科
            "aiqicha.baidu.com": 9,  # 爱企查
            "tianyancha.com": 8,  # 天眼查
            "qcc.com": 8,  # 企查查
            "zhipin.com": 7,  # BOSS直聘
            "lagou.com": 7,  # 拉勾
            "weixin": 7,  # 微信公众号
            "36kr.com": 6,  # 36kr
            "ithome.com": 6,  # IT之家
            "news": 5,  # 新闻
            "blog": 4,  # 博客
        }

        def get_priority(result: Dict[str, Any]) -> float:
            url = result.get("url", "").lower()
            title = result.get("title", "").lower()
            content = result.get("content", "")

            # 检查URL优先级
            for pattern, priority in source_priority.items():
                if pattern in url:
                    return priority

            # 检查标题是否包含企业名称
            score = 3

            # 内容长度适中
            if 100 <= len(content) <= 1000:
                score += 1

            return score

        # 排序
        sorted_results = sorted(
            search_results,
            key=get_priority,
            reverse=True
        )

        return sorted_results[:limit]

    async def _extract_pages_parallel(
        self,
        company_name: str,
        urls: List[Dict[str, Any]]
    ) -> List[ExtractedPageInfo]:
        """并行抓取页面内容"""
        from app.integrations.browser_use.automation import browser_use_integration

        # 初始化 browser-use
        await browser_use_integration.initialize()

        # 创建抓取任务
        tasks = []
        for url_info in urls:
            url = url_info.get("url", "")
            title = url_info.get("title", "")
            source_type = self._guess_source_type(url, title)

            task = self._extract_single_page(
                company_name,
                url,
                title,
                source_type
            )
            tasks.append(task)

        # 并行执行
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理结果
        extracted_pages = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                extracted_pages.append(ExtractedPageInfo(
                    url=urls[i].get("url", ""),
                    title=urls[i].get("title", ""),
                    source_type="unknown",
                    extracted_data={},
                    raw_content="",
                    success=False,
                    error=str(result)
                ))
            else:
                extracted_pages.append(result)

        return extracted_pages

    async def _extract_single_page(
        self,
        company_name: str,
        url: str,
        title: str,
        source_type: str
    ) -> ExtractedPageInfo:
        """提取单个页面内容"""
        from app.integrations.browser_use.automation import browser_use_integration

        # 确保 browser_use 已初始化
        if not browser_use_integration.is_available:
            logger.info(
                "using_http_fallback",
                reason="browser_use_not_available",
                url=url[:50]
            )
            # 回退：使用简单HTTP请求
            return await self._extract_with_http(url, title, source_type)

        try:
            # 使用 browser-use 抓取
            logger.info(
                "using_browser_use",
                url=url[:50],
                source_type=source_type
            )
            result = await asyncio.wait_for(
                browser_use_integration.scrape_company_website(
                    website_url=url,
                    extract_info=[
                        "company_introduction",
                        "products_services",
                        "company_culture",
                        "news_and_updates"
                    ]
                ),
                timeout=self.page_timeout
            )

            if result.get("success"):
                data = result.get("data", {})
                return ExtractedPageInfo(
                    url=url,
                    title=title,
                    source_type=source_type,
                    extracted_data=data.get("extracted_info", {}),
                    raw_content=str(data.get("history", "")),
                    success=True
                )
            else:
                return ExtractedPageInfo(
                    url=url,
                    title=title,
                    source_type=source_type,
                    extracted_data={},
                    raw_content="",
                    success=False,
                    error=result.get("error", "Unknown error")
                )

        except asyncio.TimeoutError:
            logger.warning(
                "browser_use_timeout",
                url=url[:50],
                timeout=self.page_timeout
            )
            return ExtractedPageInfo(
                url=url,
                title=title,
                source_type=source_type,
                extracted_data={},
                raw_content="",
                success=False,
                error="Timeout"
            )
        except Exception as e:
            logger.error(
                "browser_use_error",
                url=url[:50],
                error=str(e)
            )
            # 回退到 HTTP 请求
            logger.info("falling_back_to_http", url=url[:50])
            return await self._extract_with_http(url, title, source_type)

    async def _extract_with_http(
        self,
        url: str,
        title: str,
        source_type: str
    ) -> ExtractedPageInfo:
        """使用HTTP请求提取页面内容（备用方案）"""
        import httpx
        from bs4 import BeautifulSoup

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, follow_redirects=True)
                response.raise_for_status()

                soup = BeautifulSoup(response.text, "html.parser")

                # 提取文本内容
                # 移除脚本和样式
                for script in soup(["script", "style"]):
                    script.decompose()

                # 获取文本
                text = soup.get_text()

                # 清理空白
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                text = " ".join(chunk for chunk in chunks if chunk)

                # 限制长度
                text = text[:10000]

                return ExtractedPageInfo(
                    url=url,
                    title=title,
                    source_type=source_type,
                    extracted_data={},
                    raw_content=text,
                    success=True
                )

        except Exception as e:
            return ExtractedPageInfo(
                url=url,
                title=title,
                source_type=source_type,
                extracted_data={},
                raw_content="",
                success=False,
                error=str(e)
            )

    def _guess_source_type(self, url: str, title: str) -> str:
        """猜测来源类型"""
        url_lower = url.lower()
        title_lower = title.lower()

        if "baike" in url_lower or "百科" in title_lower:
            return "百科"
        elif "zhihu" in url_lower or "知乎" in title_lower:
            return "知乎"
        elif "weixin" in url_lower or "微信" in title_lower:
            return "微信公众号"
        elif "36kr" in url_lower or "36氪" in title_lower:
            return "科技媒体"
        elif "zhipin" in url_lower or "boss" in url_lower:
            return "招聘平台"
        elif "lagou" in url_lower or "拉勾" in title_lower:
            return "招聘平台"
        elif "tianyancha" in url_lower or "aiqicha" in url_lower or "qcc" in url_lower:
            return "企业信息平台"
        elif "news" in url_lower or "新闻" in title_lower:
            return "新闻"
        elif "blog" in url_lower or "博客" in title_lower:
            return "博客"
        elif "wikipedia" in url_lower:
            return "维基百科"
        else:
            return "其他"

    async def _summarize_pages_parallel(
        self,
        company_name: str,
        pages: List[ExtractedPageInfo]
    ) -> List[ExtractedPageInfo]:
        """使用LLM并行整理每个页面的信息"""
        try:
            llm = llm_factory.get_provider()
        except Exception as e:
            logger.warning(f"LLM not available: {e}")
            llm = None

        if not llm:
            logger.warning("LLM not available, returning raw data")
            return pages

        tasks = []
        for page in pages:
            if page.success and page.raw_content:
                task = self._summarize_single_page(llm, company_name, page)
                tasks.append(task)
            else:
                tasks.append(asyncio.coroutine(lambda p: p)(page))

        # 并行执行
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理结果
        summarized = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.warning(f"Failed to summarize page: {result}")
                summarized.append(pages[i])
            else:
                summarized.append(result)

        return summarized

    async def _summarize_single_page(
        self,
        llm: Any,
        company_name: str,
        page: ExtractedPageInfo
    ) -> ExtractedPageInfo:
        """使用LLM整理单个页面信息"""
        try:
            # 构建提示词
            prompt = PAGE_EXTRACTION_PROMPT.format(
                company_name=company_name,
                page_content=page.raw_content[:8000]  # 限制长度
            )

            # 调用LLM
            response = await llm.chat([
                {"role": "system", "content": "你是一个专业的企业信息提取助手。"},
                {"role": "user", "content": prompt}
            ])

            # 解析JSON
            import json
            import re

            # 尝试提取JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                extracted_data = json.loads(json_match.group())
            else:
                extracted_data = {}

            page.extracted_data = extracted_data
            return page

        except Exception as e:
            logger.warning(f"Failed to summarize page {page.url}: {e}")
            return page

    async def _merge_info(
        self,
        company_name: str,
        pages: List[ExtractedPageInfo]
    ) -> Dict[str, Any]:
        """使用LLM合并所有信息"""
        try:
            llm = llm_factory.get_provider()
        except Exception as e:
            logger.warning(f"LLM not available: {e}")
            llm = None

        if not llm:
            # 如果没有LLM，简单合并
            return self._simple_merge(pages)

        try:
            # 构建来源信息
            sources_info = ""
            for i, page in enumerate(pages):
                if page.success and page.extracted_data:
                    content = page.extracted_data.get("introduction", "") or \
                              page.extracted_data.get("content", "") or \
                              page.raw_content[:500]
                    sources_info += SUMMARY_FOR_MERGE.format(
                        idx=i + 1,
                        source_type=page.source_type,
                        title=page.title,
                        url=page.url,
                        content=content
                    )

            if not sources_info:
                return {"error": "No valid data to merge"}

            # 调用LLM合并
            prompt = MERGE_PROMPT.format(
                company_name=company_name,
                sources_info=sources_info
            )

            response = await llm.chat([
                {"role": "system", "content": "你是一个专业的企业信息整合专家。"},
                {"role": "user", "content": prompt}
            ])

            # 解析JSON
            import json
            import re

            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                merged_data = json.loads(json_match.group())
                return merged_data
            else:
                return self._simple_merge(pages)

        except Exception as e:
            logger.warning(f"Failed to merge info: {e}")
            return self._simple_merge(pages)

    def _simple_merge(self, pages: List[ExtractedPageInfo]) -> Dict[str, Any]:
        """简单合并（无LLM时使用）"""
        merged = {
            "company_name": "",
            "sources": [],
            "data": []
        }

        for page in pages:
            if page.success and page.extracted_data:
                merged["data"].append(page.extracted_data)
                merged["sources"].append({
                    "url": page.url,
                    "type": page.source_type
                })

        return merged


# 全局实例
enhanced_search_service = EnhancedSearchService()
