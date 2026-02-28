"""
企业全称解析工具

用于从企业简称/品牌名获取完整工商注册名称
支持多种数据源：百度百科、爱企查、天眼查、企查查等
"""
import asyncio
import re
from typing import Optional, Dict, Any, List
from urllib.parse import quote, urljoin
import httpx
from bs4 import BeautifulSoup

from app.core.logging import get_logger

logger = get_logger(__name__)


class CompanyNameResolver:
    """企业全称解析器 - 从各种数据源获取完整企业名称"""
    
    # 数据源配置
    SOURCES = {
        "baike_baidu": {
            "name": "百度百科",
            "search_url": "https://baike.baidu.com/search?word={keyword}",
            "priority": 1,
        },
        "aiqicha": {
            "name": "爱企查",
            "search_url": "https://aiqicha.baidu.com/s?q={keyword}",
            "priority": 2,
        },
        "tianyancha": {
            "name": "天眼查",
            "search_url": "https://www.tianyancha.com/search?key={keyword}",
            "priority": 3,
        },
        "qichacha": {
            "name": "企查查",
            "search_url": "https://www.qcc.com/web/search?key={keyword}",
            "priority": 4,
        },
    }
    
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._initialized = False
    
    async def initialize(self):
        """初始化HTTP客户端"""
        if not self._client:
            self._client = httpx.AsyncClient(
                timeout=10.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                }
            )
        self._initialized = True
    
    async def close(self):
        """关闭客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None
        self._initialized = False
    
    async def resolve_full_name(
        self, 
        company_name: str,
        sources: Optional[List[str]] = None
    ) -> Optional[str]:
        """
        解析企业完整名称
        
        Args:
            company_name: 企业简称或品牌名
            sources: 指定数据源列表，None表示使用所有可用源
            
        Returns:
            完整企业名称，如果找不到则返回None
        """
        if not self._initialized:
            await self.initialize()
        
        sources_to_try = sources or list(self.SOURCES.keys())
        
        # 并行查询多个数据源
        tasks = []
        for source_key in sources_to_try:
            if source_key in self.SOURCES:
                tasks.append(self._try_source(source_key, company_name))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 选择最佳结果（最长且包含公司后缀的名称）
        best_result = None
        best_score = 0
        
        for result in results:
            if isinstance(result, Exception):
                continue
            if not result:
                continue
            
            score = self._calculate_name_score(result)
            if score > best_score:
                best_score = score
                best_result = result
        
        if best_result:
            logger.info(
                "company_name_resolved",
                input=company_name,
                output=best_result,
                score=best_score
            )
        
        return best_result
    
    async def _try_source(self, source_key: str, company_name: str) -> Optional[str]:
        """尝试从指定数据源获取完整名称"""
        try:
            source_config = self.SOURCES[source_key]
            search_url = source_config["search_url"].format(keyword=quote(company_name))
            
            response = await self._client.get(search_url, timeout=8.0)
            if response.status_code != 200:
                return None
            
            html = response.text
            final_url = str(response.url)
            
            # 根据不同数据源使用不同的解析方法
            parser_map = {
                "baike_baidu": self._parse_baike,
                "aiqicha": self._parse_aiqicha,
                "tianyancha": self._parse_tianyancha,
                "qichacha": self._parse_qichacha,
            }
            
            parser = parser_map.get(source_key)
            if parser:
                return await parser(html, final_url, company_name)
            
            return None
            
        except Exception as e:
            logger.debug(f"source_parse_failed", source=source_key, error=str(e))
            return None
    
    async def _parse_baike(self, html: str, url: str, keyword: str) -> Optional[str]:
        """解析百度百科页面"""
        # 从title提取
        title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
        if title_match:
            title = title_match.group(1).strip()
            # 清理后缀
            for suffix in ['_百度百科', ' - 百度百科', '| 百度百科']:
                if suffix in title:
                    title = title.split(suffix)[0].strip()
            if self._is_valid_company_name(title):
                return title
        
        # 从基本信息表格提取
        soup = BeautifulSoup(html, 'html.parser')
        info_items = soup.select('.basicInfo-item')
        for item in info_items:
            text = item.get_text(strip=True)
            if any(key in text for key in ['公司名称', '企业名称', '全称', '中文名']):
                # 查找下一个元素作为值
                next_item = item.find_next_sibling()
                if next_item:
                    name = next_item.get_text(strip=True)
                    if self._is_valid_company_name(name):
                        return name
        
        return None
    
    async def _parse_aiqicha(self, html: str, url: str, keyword: str) -> Optional[str]:
        """解析爱企查页面"""
        # 从title提取
        title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
        if title_match:
            title = title_match.group(1).strip()
            for suffix in ['_爱企查', ' - 爱企查']:
                if suffix in title:
                    title = title.split(suffix)[0].strip()
            if self._is_valid_company_name(title):
                return title
        
        # 从页面内容提取
        patterns = [
            r'公司名称[：:]\s*([^<\n]+(?:有限公司|有限责任公司|股份有限公司))',
            r'data-ent-name="([^"]+)"',
            r'class="company-name[^"]*"[^>]*>([^<]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                name = match.group(1).strip()
                if self._is_valid_company_name(name):
                    return name
        
        return None
    
    async def _parse_tianyancha(self, html: str, url: str, keyword: str) -> Optional[str]:
        """解析天眼查页面"""
        title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
        if title_match:
            title = title_match.group(1).strip()
            for suffix in ['_天眼查', ' - 天眼查']:
                if suffix in title:
                    title = title.split(suffix)[0].strip()
            if self._is_valid_company_name(title):
                return title
        
        # 天眼查通常有json数据
        json_match = re.search(r'"companyName"[\s:]*"([^"]+)"', html)
        if json_match:
            name = json_match.group(1)
            if self._is_valid_company_name(name):
                return name
        
        return None
    
    async def _parse_qichacha(self, html: str, url: str, keyword: str) -> Optional[str]:
        """解析企查查页面"""
        title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
        if title_match:
            title = title_match.group(1).strip()
            for suffix in ['_企查查', ' - 企查查']:
                if suffix in title:
                    title = title.split(suffix)[0].strip()
            if self._is_valid_company_name(title):
                return title
        
        patterns = [
            r'class="company-name"[^>]*>([^<]+)',
            r'"Name"[\s:]*"([^"]+(?:有限公司|有限责任公司|股份有限公司))"',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                name = match.group(1).strip()
                if self._is_valid_company_name(name):
                    return name
        
        return None
    
    def _is_valid_company_name(self, name: str) -> bool:
        """验证是否是有效的企业名称"""
        if not name or len(name) < 4 or len(name) > 100:
            return False
        
        # 必须包含公司类型后缀
        company_suffixes = ['有限公司', '有限责任公司', '股份有限公司', '股份公司']
        if not any(suffix in name for suffix in company_suffixes):
            return False
        
        # 不能包含明显无效的内容
        invalid_keywords = ['广告', '推广', '赞助商', '搜索结果', '百度百科']
        if any(kw in name for kw in invalid_keywords):
            return False
        
        return True
    
    def _calculate_name_score(self, name: str) -> int:
        """计算企业名称的质量分数"""
        score = 0
        
        # 基础长度分
        score += min(len(name), 50)
        
        # 包含地区前缀加分
        regions = ['北京', '上海', '深圳', '广州', '杭州', '南京', '苏州', '成都', '武汉', '天津']
        for region in regions:
            if region in name:
                score += 5
                break
        
        # 包含完整公司后缀加分
        if '有限责任公司' in name or '股份有限公司' in name:
            score += 10
        elif '有限公司' in name:
            score += 5
        
        # 排除可能的问题名称
        if any(kw in name for kw in ['广告', '推广', '赞助商']):
            score -= 50
        
        return score


# 全局解析器实例
company_name_resolver = CompanyNameResolver()


async def resolve_company_full_name(company_name: str) -> Optional[str]:
    """
    便捷函数：解析企业完整名称
    
    Args:
        company_name: 企业简称或品牌名
        
    Returns:
        完整企业名称，如果找不到则返回原名称
        
    Example:
        >>> full_name = await resolve_company_full_name("中农网")
        >>> print(full_name)  # "深圳市中农网有限公司"
    """
    # 如果已经是完整名称，直接返回
    suffixes = ['有限公司', '有限责任公司', '股份有限公司', '股份公司']
    if any(suffix in company_name for suffix in suffixes) and len(company_name) >= 8:
        return company_name
    
    try:
        resolver = CompanyNameResolver()
        await resolver.initialize()
        
        result = await resolver.resolve_full_name(company_name)
        
        await resolver.close()
        
        return result or company_name
        
    except Exception as e:
        logger.warning("resolve_full_name_failed", company=company_name, error=str(e))
        return company_name
