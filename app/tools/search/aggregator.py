"""
多源搜索聚合器 - 从多个搜索引擎获取并整合结果
支持：Tavily、Serper、DuckDuckGo、Bing、百度千帆 等
"""
import asyncio
import hashlib
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse
from app.core.logging import get_logger
from app.tools.search.engines import (
    TavilySearchTool,
    SerperSearchTool,
    DuckDuckGoSearchTool,
    BingSearchTool
)
from app.tools.search.qianfan_search import QianfanBaiduSearchTool
from app.tools.search.social_platforms import social_search_tool

logger = get_logger(__name__)


class MultiSourceSearchAggregator:
    """
    多源搜索聚合器
    同时查询多个搜索引擎，智能整合结果
    """
    
    def __init__(self):
        # 初始化所有可用的搜索工具
        self.tools = {
            "tavily": TavilySearchTool(),
            "serper": SerperSearchTool(),
            "duckduckgo": DuckDuckGoSearchTool(),
            "bing": BingSearchTool(),
            "qianfan_baidu": QianfanBaiduSearchTool(),  # 百度千帆搜索
        }
        
        # 数据源权重配置
        self.source_weights = {
            # 企业信息源（高权重）- 百度生态
            "aiqicha.baidu.com": 100,
            "qcc.com": 95,
            "tianyancha.com": 90,
            "qixin.com": 85,
            "baike.baidu.com": 80,
            
            # 权威媒体和官网（中高权重）
            "gov.cn": 75,  # 政府网站
            "org.cn": 70,  # 组织机构
            
            # 搜索工具权重
            "qianfan_baidu": 85,  # 百度千帆搜索 - 适合中文企业信息
            "tavily": 50,
            "serper": 45,
            "duckduckgo": 40,
            "bing": 40,
        }
        
        logger.info("multi_source_aggregator_initialized", 
                   tools=list(self.tools.keys()))
    
    async def search_enterprise(
        self,
        company_name: str,
        max_results: int = 10,
        timeout: float = 30.0
    ) -> List[Dict[str, Any]]:
        """
        多源企业搜索 - 聚合多个搜索引擎结果
        
        Args:
            company_name: 企业名称
            max_results: 最大返回结果数
            timeout: 搜索超时时间
            
        Returns:
            聚合排序后的企业信息列表
        """
        # 构建多个搜索查询
        queries = self._build_enterprise_queries(company_name)
        
        # 并发执行所有搜索
        all_results = []
        
        # 为每个查询并行执行多个搜索工具
        search_tasks = []
        for query in queries:
            for tool_name, tool in self.tools.items():
                if tool.enabled:
                    task = self._search_with_tool(
                        tool, tool_name, query, 
                        max_results=5, timeout=timeout
                    )
                    search_tasks.append(task)
        
        # 执行所有搜索任务
        results_list = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        # 收集所有结果
        for result in results_list:
            if isinstance(result, list):
                all_results.extend(result)
            elif isinstance(result, Exception):
                logger.warning(f"Search task failed: {result}")
        
        logger.info(
            "multi_source_search_completed",
            company=company_name,
            raw_results=len(all_results),
            sources=len([r for r in results_list if isinstance(r, list)])
        )
        
        # 智能聚合结果
        aggregated = self._aggregate_results(all_results, company_name)
        
        # 返回前N个结果
        return aggregated[:max_results]
    
    def _build_enterprise_queries(self, company_name: str) -> List[str]:
        """构建企业搜索查询 - 优化查询策略提高召回率"""
        queries = [
            # 直接搜索企业名称（最重要）
            company_name,
            f"{company_name} 公司",
            
            # 专业企业信息平台查询
            f"{company_name} 爱企查",
            f"{company_name} 企查查", 
            f"{company_name} 天眼查",
            
            # site限定搜索
            f"site:aiqicha.baidu.com {company_name}",
            f"site:qcc.com {company_name}",
            f"site:tianyancha.com {company_name}",
            
            # 工商信息查询
            f"{company_name} 工商信息 注册",
            f"{company_name} 企业信息 法人",
        ]
        
        # 如果名称包含地区前缀，增加不带地区的搜索
        regions = ["深圳", "北京", "上海", "广州", "杭州", "成都", "武汉", 
                   "南京", "西安", "重庆", "天津", "苏州", "市"]
        for region in regions:
            if company_name.startswith(region) or f"{region}市" in company_name:
                # 去掉地区前缀再搜索一次
                stripped_name = company_name.replace(f"{region}市", "").replace(region, "").strip()
                if len(stripped_name) >= 2:
                    queries.append(f"{stripped_name} 公司")
                break
        
        return queries
    
    async def _search_with_tool(
        self,
        tool: Any,
        tool_name: str,
        query: str,
        max_results: int = 5,
        timeout: float = 30.0
    ) -> List[Dict[str, Any]]:
        """使用指定搜索工具执行查询"""
        try:
            # 添加超时控制
            results = await asyncio.wait_for(
                tool.search(query, max_results=max_results),
                timeout=timeout
            )
            
            # 标记结果来源
            for result in results:
                result["_search_tool"] = tool_name
                result["_search_query"] = query
            
            return results
            
        except asyncio.TimeoutError:
            logger.warning(f"Search timeout: {tool_name} - {query}")
            return []
        except Exception as e:
            logger.error(f"Search failed: {tool_name} - {query} - {e}")
            return []
    
    def _aggregate_results(
        self,
        results: List[Dict[str, Any]],
        query_name: str
    ) -> List[Dict[str, Any]]:
        """
        智能聚合多个搜索结果
        
        策略：
        1. URL去重
        2. 内容相似度去重
        3. 根据数据源质量评分
        4. 根据与企业名称的相关性评分
        """
        # 第一步：URL去重
        url_groups = self._group_by_url(results)
        
        # 第二步：合并相同URL的结果（取最佳信息）
        merged_results = []
        for url, group in url_groups.items():
            merged = self._merge_result_group(group)
            merged_results.append(merged)
        
        # 第三步：内容相似度去重
        unique_results = self._deduplicate_by_content(merged_results)
        
        # 第四步：计算综合得分并排序
        scored_results = []
        for result in unique_results:
            score = self._calculate_composite_score(result, query_name)
            result["_composite_score"] = score
            scored_results.append(result)
        
        # 按得分排序
        scored_results.sort(
            key=lambda x: x.get("_composite_score", 0),
            reverse=True
        )
        
        return scored_results
    
    def _group_by_url(
        self,
        results: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """按URL分组结果"""
        groups = {}
        
        for result in results:
            url = result.get("url", "")
            if not url:
                # 没有URL的结果使用内容hash作为key
                content = result.get("content", "") or result.get("title", "")
                url = f"hash://{hashlib.md5(content.encode()).hexdigest()[:16]}"
            
            # 规范化URL
            normalized_url = self._normalize_url(url)
            
            if normalized_url not in groups:
                groups[normalized_url] = []
            groups[normalized_url].append(result)
        
        return groups
    
    def _normalize_url(self, url: str) -> str:
        """规范化URL用于去重"""
        try:
            parsed = urlparse(url)
            # 移除www前缀
            netloc = parsed.netloc.replace("www.", "")
            # 移除末尾斜杠
            path = parsed.path.rstrip("/")
            # 忽略查询参数（某些情况下保留）
            return f"{netloc}{path}"
        except:
            return url
    
    def _merge_result_group(
        self,
        group: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """合并相同URL的多个搜索结果"""
        if not group:
            return {}
        
        # 取第一个作为基础
        merged = dict(group[0])
        
        # 合并所有来源
        sources = set()
        scores = []
        
        for result in group:
            if result.get("_search_tool"):
                sources.add(result["_search_tool"])
            if result.get("score"):
                scores.append(result["score"])
        
        merged["_sources"] = list(sources)
        merged["_source_count"] = len(sources)
        
        # 取最高分数
        if scores:
            merged["_max_score"] = max(scores)
        
        return merged
    
    def _deduplicate_by_content(
        self,
        results: List[Dict[str, Any]],
        similarity_threshold: float = 0.65,
        title_similarity_threshold: float = 0.85
    ) -> List[Dict[str, Any]]:
        """基于内容和标题相似度去重"""
        unique_results = []
        seen_titles = {}  # 用于标题去重
        
        for result in results:
            content = result.get("content", "") or result.get("title", "")
            title = result.get("title", "").strip().lower()
            
            # 1. 基于标题的去重（更严格）
            is_duplicate_by_title = False
            if title:
                # 规范化标题用于比较
                normalized_title = title.replace(" ", "").replace("\n", "")
                
                for existing_normalized, existing_title in seen_titles.items():
                    # 检查标题是否完全相同或高度相似
                    if normalized_title == existing_normalized:
                        is_duplicate_by_title = True
                        break
                    # 检查标题相似度
                    title_similarity = self._calculate_text_similarity(title, existing_title)
                    if title_similarity > title_similarity_threshold:
                        is_duplicate_by_title = True
                        break
                
                if not is_duplicate_by_title:
                    seen_titles[normalized_title] = title
            
            if is_duplicate_by_title:
                continue
            
            # 2. 基于内容的去重
            is_duplicate_by_content = False
            for existing in unique_results:
                existing_content = existing.get("content", "") or existing.get("title", "")
                similarity = self._calculate_text_similarity(content, existing_content)
                
                if similarity > similarity_threshold:
                    # 保留得分更高的结果
                    if result.get("_composite_score", 0) > existing.get("_composite_score", 0):
                        existing.update(result)
                    is_duplicate_by_content = True
                    break
            
            if not is_duplicate_by_content:
                unique_results.append(result)
        
        return unique_results
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算两段文本的相似度（简单的Jaccard相似度）"""
        if not text1 or not text2:
            return 0.0
        
        # 提取关键词集合
        def extract_keywords(text: str) -> Set[str]:
            import re
            # 提取中文和英文单词
            words = re.findall(r'[\u4e00-\u9fff]{2,}|[a-zA-Z]{3,}', text.lower())
            return set(words)
        
        set1 = extract_keywords(text1)
        set2 = extract_keywords(text2)
        
        if not set1 or not set2:
            return 0.0
        
        # Jaccard相似度
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_composite_score(
        self,
        result: Dict[str, Any],
        query_name: str
    ) -> float:
        """计算综合得分"""
        score = 0.0
        
        # 1. 数据源权重得分
        url = result.get("url", "")
        domain = urlparse(url).netloc.lower()
        
        # 检查是否是高权重域名
        for pattern, weight in self.source_weights.items():
            if pattern in domain:
                score += weight
                break
        else:
            # 使用原始搜索工具的得分
            score += self.source_weights.get(
                result.get("_search_tool", ""), 
                30  # 默认权重
            )
        
        # 2. 多源验证加分
        source_count = result.get("_source_count", 1)
        score += min(source_count * 5, 20)  # 最多加20分
        
        # 3. 原始搜索分数
        max_score = result.get("_max_score", 0)
        score += max_score * 10
        
        # 4. 内容质量分
        content = result.get("content", "")
        title = result.get("title", "")
        
        # 内容长度适中（100-1000字符）加分
        if 100 <= len(content) <= 1000:
            score += 5
        
        # 5. 与企业名称的相关性
        company_name_lower = query_name.lower()
        title_lower = title.lower()
        content_lower = content.lower()
        
        if company_name_lower in title_lower:
            score += 20  # 标题中包含企业名
        if company_name_lower in content_lower:
            score += 10  # 内容中包含企业名
        
        return score


# 全局实例
search_aggregator = MultiSourceSearchAggregator()
