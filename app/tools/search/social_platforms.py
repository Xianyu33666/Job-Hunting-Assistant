"""
社交平台搜索工具
支持小红书、知乎、职友集、脉脉等平台的搜索
"""
import asyncio
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.tools.search.engines import BaseSearchTool

logger = get_logger(__name__)


class SocialPlatformSearchTool(BaseSearchTool):
    """社交平台搜索工具 - 通过通用搜索引擎搜索社交平台内容"""
    
    def __init__(self):
        super().__init__("social_platforms")
        self.enabled = True
        self.platforms = {
            "xiaohongshu": {
                "name": "小红书",
                "domain": "xiaohongshu.com",
                "search_suffix": "site:xiaohongshu.com"
            },
            "zhihu": {
                "name": "知乎",
                "domain": "zhihu.com",
                "search_suffix": "site:zhihu.com"
            },
            "zhiyouji": {
                "name": "职友集",
                "domain": "jobui.com",
                "search_suffix": "site:jobui.com"
            },
            "maimai": {
                "name": "脉脉",
                "domain": "maimai.cn",
                "search_suffix": "site:maimai.cn"
            },
            "lagou": {
                "name": "拉勾网",
                "domain": "lagou.com",
                "search_suffix": "site:lagou.com"
            },
            "boss": {
                "name": "BOSS直聘",
                "domain": "zhipin.com",
                "search_suffix": "site:zhipin.com"
            },
            "kanzhun": {
                "name": "看准网",
                "domain": "kanzhun.com",
                "search_suffix": "site:kanzhun.com"
            }
        }
    
    async def search_company_reviews(
        self,
        company_name: str,
        platform: Optional[str] = None,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        搜索企业员工评价
        
        Args:
            company_name: 企业名称
            platform: 指定平台（可选）
            max_results: 最大结果数
            
        Returns:
            评价列表
        """
        results = []
        
        # 导入搜索引擎
        try:
            from app.tools.search.engines import DuckDuckGoSearchTool
            search_engine = DuckDuckGoSearchTool()
        except Exception as e:
            logger.error("failed_to_init_search_engine", error=str(e))
            return results
        
        # 构建搜索查询
        review_keywords = ["员工评价", "工作体验", "面试经验", "薪资待遇", "加班"]
        
        platforms_to_search = [platform] if platform else list(self.platforms.keys())
        
        for platform_key in platforms_to_search:
            if platform_key not in self.platforms:
                continue
                
            platform_info = self.platforms[platform_key]
            
            for keyword in review_keywords[:3]:  # 每个平台搜索3个关键词
                try:
                    query = f"{company_name} {keyword} {platform_info['search_suffix']}"
                    search_results = await search_engine.search(query, max_results=3)
                    
                    for result in search_results:
                        # 标记来源平台
                        result["source_platform"] = platform_info["name"]
                        result["source_type"] = "员工评价"
                        result["search_keyword"] = keyword
                        results.append(result)
                        
                except Exception as e:
                    logger.warning(
                        "platform_search_failed",
                        platform=platform_key,
                        keyword=keyword,
                        error=str(e)
                    )
                    continue
        
        # 去重
        seen_urls = set()
        unique_results = []
        for r in results:
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(r)
        
        return unique_results[:max_results]
    
    async def search_company_salary(
        self,
        company_name: str,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        搜索企业薪资数据
        
        Args:
            company_name: 企业名称
            max_results: 最大结果数
            
        Returns:
            薪资数据列表
        """
        results = []
        
        try:
            from app.tools.search.engines import DuckDuckGoSearchTool
            search_engine = DuckDuckGoSearchTool()
        except Exception as e:
            logger.error("failed_to_init_search_engine", error=str(e))
            return results
        
        # 薪资相关搜索
        salary_platforms = ["kanzhun", "zhiyouji", "lagou", "boss"]
        salary_keywords = ["薪资", "工资待遇", "薪酬水平", "年终奖"]
        
        for platform_key in salary_platforms:
            if platform_key not in self.platforms:
                continue
                
            platform_info = self.platforms[platform_key]
            
            for keyword in salary_keywords[:2]:
                try:
                    query = f"{company_name} {keyword} {platform_info['search_suffix']}"
                    search_results = await search_engine.search(query, max_results=2)
                    
                    for result in search_results:
                        result["source_platform"] = platform_info["name"]
                        result["source_type"] = "薪资数据"
                        result["search_keyword"] = keyword
                        results.append(result)
                        
                except Exception as e:
                    logger.warning(
                        "salary_search_failed",
                        platform=platform_key,
                        error=str(e)
                    )
                    continue
        
        # 去重
        seen_urls = set()
        unique_results = []
        for r in results:
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(r)
        
        return unique_results[:max_results]
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        通用搜索接口
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            **kwargs: 其他参数
            
        Returns:
            搜索结果列表
        """
        search_type = kwargs.get("search_type", "general")
        company_name = kwargs.get("company_name", query)
        
        if search_type == "reviews":
            return await self.search_company_reviews(company_name, max_results=max_results)
        elif search_type == "salary":
            return await self.search_company_salary(company_name, max_results=max_results)
        else:
            # 通用搜索
            try:
                from app.tools.search.engines import DuckDuckGoSearchTool
                search_engine = DuckDuckGoSearchTool()
                return await search_engine.search(query, max_results=max_results)
            except Exception as e:
                logger.error("general_search_failed", error=str(e))
                return []


# 全局实例
social_search_tool = SocialPlatformSearchTool()
