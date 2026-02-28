"""
企业模糊搜索服务模块 - 重构版

多层级搜索策略：
1. 官方API（爱企查、天眼查、企查查）- 需要API密钥
2. LLM搜索（OpenAI/Claude/DeepSeek/Qwen）- 需要API密钥
3. 免费网页搜索（百度、必应、搜狗）- 无需API密钥
4. 企业官网解析 - 无需API密钥

特性：
- 所有API调用前必须检查密钥，避免无效调用导致超时
- 不返回模拟数据，搜不到就是搜不到
- 多源并行搜索，带超时保护
- 智能结果去重和排序
"""
import asyncio
import hashlib
import json
import random
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Tuple
from urllib.parse import quote, urlencode, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import settings
from app.core.logging import get_logger
from app.services.llm.factory import llm_factory
from app.tools.search.company_name_resolver import company_name_resolver
from app.utils.data_label import DataLabelManager
from app.utils.data_validation import DataValidator

logger = get_logger(__name__)


@dataclass
class CompanyInfo:
    """企业信息数据类"""
    name: str  # 规范化后的完整企业名称
    credit_code: Optional[str] = None  # 统一社会信用代码
    legal_person: Optional[str] = None  # 法定代表人
    registered_capital: Optional[str] = None  # 注册资本
    establishment_date: Optional[str] = None  # 成立日期
    status: Optional[str] = None  # 经营状态
    industry: Optional[str] = None  # 所属行业
    source: str = ""  # 数据来源
    source_url: Optional[str] = None  # 详情页链接
    relevance_score: float = 0.0  # 相关度 0-100
    # 新增字段
    aliases: List[str] = field(default_factory=list)  # 别名列表（简称、曾用名等）
    matched_name: Optional[str] = None  # 原始搜索匹配到的名称
    completeness_score: float = 0.0  # 名称完整度评分
    region: Optional[str] = None  # 企业所在地区
    core_name: Optional[str] = None  # 核心名称（去掉地区和公司类型后缀）
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "name": self.name,
            "credit_code": self.credit_code,
            "legal_person": self.legal_person,
            "registered_capital": self.registered_capital,
            "establishment_date": self.establishment_date,
            "status": self.status,
            "industry": self.industry,
            "source": self.source,
            "source_url": self.source_url,
            "relevance_score": round(self.relevance_score, 2),
            "aliases": self.aliases,
            "completeness_score": round(self.completeness_score, 2),
            "region": self.region,
            "core_name": self.core_name,
        }
        
        # 只有当 matched_name 与 name 不同时才包含该字段
        if self.matched_name and self.matched_name != self.name:
            result["matched_name"] = self.matched_name
        
        return result
    
    def to_dict_with_validation(self) -> Dict[str, Any]:
        """
        转换为字典（带数据验证信息）
        
        Returns:
            包含数据验证标签的字典
        """
        base_dict = self.to_dict()
        
        # 添加验证信息
        validation = DataValidator.validate_company_data(base_dict)
        label = DataLabelManager.get_label({
            "source": self.source,
            "sources": self.source.split(", ") if "," in self.source else [self.source]
        })
        
        base_dict["_validation"] = validation
        base_dict["_label"] = label
        base_dict["_trust_level"] = self._calculate_trust_level()
        
        return base_dict
    
    def _calculate_trust_level(self) -> float:
        """计算信任等级"""
        # 数据源信任等级映射
        trust_levels = {
            "爱企查": 0.95,
            "天眼查": 0.95,
            "企查查": 0.95,
            "国家企业信用信息公示系统": 1.0,
            "官方网站": 0.9,
            "LLM搜索": 0.75,
            "百度网页搜索": 0.6,
            "必应网页搜索": 0.6,
            "搜狗网页搜索": 0.55,
            "招聘平台": 0.7,
            "职场社区": 0.6,
            "新闻媒体报道": 0.75,
            "搜索引擎": 0.5,
        }
        
        # 基于数据源计算
        if "," in self.source:
            sources = [s.strip() for s in self.source.split(",")]
            scores = [trust_levels.get(s, 0.5) for s in sources]
            return round(sum(scores) / len(scores), 2) if scores else 0.5
        
        return round(trust_levels.get(self.source, 0.5), 2)
    
    def get_unique_key(self) -> str:
        """生成唯一标识键（用于去重）"""
        # 优先使用统一社会信用代码
        if self.credit_code:
            return self.credit_code
        # 其次使用规范化后的企业名称
        normalized_name = re.sub(r'(有限公司|有限责任公司|股份有限公司|股份公司|集团)$', '', self.name)
        return normalized_name.strip().lower()


class CacheManager:
    """简单的内存缓存管理器"""
    
    def __init__(self, ttl_seconds: int = 1800):
        """
        初始化缓存管理器
        
        Args:
            ttl_seconds: 缓存过期时间（秒），默认30分钟
        """
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._ttl = ttl_seconds
        self._lock = asyncio.Lock()
    
    def _generate_key(self, prefix: str, params: Dict[str, Any]) -> str:
        """生成缓存键"""
        param_str = json.dumps(params, sort_keys=True, ensure_ascii=False)
        return f"{prefix}:{hashlib.md5(param_str.encode()).hexdigest()}"
    
    async def get(self, prefix: str, params: Dict[str, Any]) -> Optional[Any]:
        """获取缓存数据"""
        async with self._lock:
            key = self._generate_key(prefix, params)
            if key in self._cache:
                entry = self._cache[key]
                if datetime.now() < entry["expires_at"]:
                    logger.debug("cache_hit", key=key)
                    return entry["data"]
                else:
                    # 过期清理
                    del self._cache[key]
                    logger.debug("cache_expired", key=key)
            return None
    
    async def set(self, prefix: str, params: Dict[str, Any], data: Any):
        """设置缓存数据"""
        async with self._lock:
            key = self._generate_key(prefix, params)
            self._cache[key] = {
                "data": data,
                "expires_at": datetime.now() + timedelta(seconds=self._ttl)
            }
            logger.debug("cache_set", key=key)
    
    async def clear_expired(self):
        """清理过期缓存"""
        async with self._lock:
            now = datetime.now()
            expired_keys = [
                key for key, entry in self._cache.items()
                if now > entry["expires_at"]
            ]
            for key in expired_keys:
                del self._cache[key]
            if expired_keys:
                logger.info("cache_cleared_expired", count=len(expired_keys))
    
    async def clear_all(self):
        """清除所有缓存"""
        async with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info("cache_cleared_all", count=count)
            return count


class BaseCompanySource(ABC):
    """企业数据源基类"""
    
    # User-Agent池，用于反爬虫
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    ]
    
    def __init__(self, name: str, priority: int = 100):
        """
        初始化数据源
        
        Args:
            name: 数据源名称
            priority: 优先级（数值越小优先级越高）
        """
        self.name = name
        self.priority = priority
        self.enabled = True
        self._client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    async def initialize(self):
        """初始化HTTP客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,  # 允许自动跟随重定向（如Bing重定向到cn.bing.com）
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
                headers={
                    "User-Agent": random.choice(self.USER_AGENTS),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Cache-Control": "no-cache",
                }
            )
    
    async def close(self):
        """关闭HTTP客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None
    
    def _get_random_headers(self) -> Dict[str, str]:
        """获取随机请求头"""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Cache-Control": "no-cache",
        }
    
    async def _get_with_retry(
        self, 
        url: str, 
        retries: int = 3, 
        timeout: float = 10.0,
        **kwargs
    ) -> httpx.Response:
        """带重试的GET请求"""
        for i in range(retries):
            try:
                headers = kwargs.pop("headers", self._get_random_headers())
                response = await self._client.get(
                    url, 
                    headers=headers, 
                    timeout=timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response
            except Exception as e:
                if i == retries - 1:
                    raise
                wait_time = 1 * (i + 1) + random.uniform(0, 1)
                logger.warning(f"request_retry", url=url, attempt=i+1, error=str(e))
                await asyncio.sleep(wait_time)
    
    @abstractmethod
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """
        搜索企业
        
        Args:
            keyword: 搜索关键词
            limit: 返回结果数量限制
            
        Returns:
            企业信息列表
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查数据源是否可用（配置了API密钥等）"""
        pass
    
    def _calculate_relevance_score(self, keyword: str, company_name: str) -> float:
        """
        计算相关度评分 - 改进版
        
        评分规则：
        1. 完全匹配：100分
        2. 企业名称以关键词开头：90-100分
        3. 企业名称包含关键词：70-90分
        4. 关键词包含企业核心名称：50-70分
        5. 模糊匹配（关键词中至少50%的字符出现在企业名称中）：10-50分
        6. 完全不匹配：0分
        
        Args:
            keyword: 搜索关键词
            company_name: 企业名称
            
        Returns:
            相关度评分 0-100
        """
        keyword_lower = keyword.lower().strip()
        name_lower = company_name.lower().strip()
        
        # 移除常见公司后缀进行比较
        suffixes = ['有限公司', '有限责任公司', '股份有限公司', '股份公司', '集团有限公司', '集团公司', '集团']
        name_without_suffix = name_lower
        for suffix in suffixes:
            name_without_suffix = name_without_suffix.replace(suffix, '')
        name_without_suffix = name_without_suffix.strip()
        
        # 完全匹配
        if keyword_lower == name_lower or keyword_lower == name_without_suffix:
            return 100.0
        
        # 开头匹配（企业名称以关键词开头）
        if name_lower.startswith(keyword_lower) or name_without_suffix.startswith(keyword_lower):
            match_ratio = len(keyword_lower) / max(len(name_lower), 1)
            return 90.0 + match_ratio * 10
        
        # 包含匹配（企业名称包含关键词）
        if keyword_lower in name_lower or keyword_lower in name_without_suffix:
            match_ratio = len(keyword_lower) / max(len(name_lower), 1)
            return 70.0 + match_ratio * 20
        
        # 关键词包含企业核心名称（如搜索"中农网"匹配"深圳市中农网有限公司"）
        if name_without_suffix and name_without_suffix in keyword_lower:
            match_ratio = len(name_without_suffix) / max(len(keyword_lower), 1)
            return 50.0 + match_ratio * 20
        
        # 模糊匹配：检查关键词中至少50%的字符是否出现在企业名称中
        keyword_chars = set(keyword_lower)
        name_chars = set(name_lower)
        
        if keyword_chars:
            # 计算字符匹配比例
            matched_chars = keyword_chars & name_chars
            char_match_ratio = len(matched_chars) / len(keyword_chars)
            
            # 只有当至少50%的关键词字符匹配时才给分，否则返回0
            if char_match_ratio >= 0.5:
                return 10.0 + char_match_ratio * 40
            else:
                # 字符匹配度过低，视为不相关
                return 0.0
        
        return 0.0


# =============================================================================
# 第1层：官方API数据源
# =============================================================================

class AichachaSource(BaseCompanySource):
    """爱企查数据源"""
    
    API_BASE = "https://aiqicha.baidu.com"
    
    def __init__(self):
        super().__init__(name="爱企查", priority=10)
        self.api_key = getattr(settings, 'AICHA_API_KEY', None)
    
    def is_available(self) -> bool:
        # 检查API密钥是否存在
        available = bool(self.api_key)
        if not available:
            logger.debug("aichacha_not_available", reason="api_key_not_configured")
        return available
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """使用爱企查API搜索企业"""
        # API密钥检查 - 必须在做任何网络请求前检查
        if not self.api_key:
            logger.info("aichacha_skip_no_api_key")
            return []
        
        if not self._client:
            await self.initialize()
        
        companies = []
        try:
            # 爱企查搜索API（使用网页端API模拟）
            search_url = f"{self.API_BASE}/s/l"
            params = {
                "q": keyword,
                "t": 0,  # 搜索类型：企业
                "p": 1,
                "s": limit * 2  # 多获取一些用于过滤
            }
            
            logger.info("aichacha_search_start", keyword=keyword)
            
            # 首先获取必要的cookies
            await self._client.get(self.API_BASE)
            
            response = await self._client.get(
                search_url,
                params=params,
                headers={
                    "Referer": f"{self.API_BASE}/s?q={quote(keyword)}",
                    "X-Requested-With": "XMLHttpRequest"
                }
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("status") == 0 and "data" in data:
                result_list = data["data"].get("resultList", [])
                
                for item in result_list[:limit]:
                    company = CompanyInfo(
                        name=item.get("titleName", "").strip(),
                        credit_code=item.get("regNo"),
                        legal_person=item.get("legalPerson"),
                        registered_capital=item.get("regCapital"),
                        establishment_date=item.get("startDate"),
                        status=item.get("openStatus"),
                        industry=item.get("industry"),
                        source=self.name,
                        source_url=f"{self.API_BASE}/company_detail_{item.get('pid', '')}",
                        relevance_score=self._calculate_relevance_score(
                            keyword, item.get("titleName", "")
                        )
                    )
                    companies.append(company)
                
                logger.info(
                    "aichacha_search_success",
                    keyword=keyword,
                    count=len(companies)
                )
            else:
                logger.warning(
                    "aichacha_search_no_result",
                    keyword=keyword,
                    response_status=data.get("status")
                )
                
        except httpx.HTTPStatusError as e:
            logger.error(
                "aichacha_search_http_error",
                keyword=keyword,
                status_code=e.response.status_code,
                error=str(e)
            )
        except Exception as e:
            logger.error("aichacha_search_error", keyword=keyword, error=str(e))
        
        return companies


class TianyanchaSource(BaseCompanySource):
    """天眼查数据源"""
    
    API_BASE = "https://open.tianyancha.com/api"
    
    def __init__(self):
        super().__init__(name="天眼查", priority=20)
        self.api_key = getattr(settings, 'TIANYANCHA_API_KEY', None)
    
    def is_available(self) -> bool:
        # 检查API密钥是否存在
        available = bool(self.api_key)
        if not available:
            logger.debug("tianyancha_not_available", reason="api_key_not_configured")
        return available
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """使用天眼查API搜索企业"""
        # API密钥检查
        if not self.api_key:
            logger.info("tianyancha_skip_no_api_key")
            return []
        
        if not self._client:
            await self.initialize()
        
        companies = []
        try:
            # 天眼查搜索API v2
            search_url = f"{self.API_BASE}/v2/search"
            params = {
                "word": keyword,
                "pageSize": limit * 2,
                "pageNum": 1,
                "type": "company"  # 只搜索企业
            }
            
            headers = {
                "Authorization": self.api_key,
                "Content-Type": "application/json"
            }
            
            logger.info("tianyancha_search_start", keyword=keyword)
            
            response = await self._client.get(
                search_url,
                params=params,
                headers=headers
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("error_code") == 0 and "result" in data:
                items = data["result"].get("items", [])
                
                for item in items[:limit]:
                    company = CompanyInfo(
                        name=item.get("name", "").strip(),
                        credit_code=item.get("creditCode"),
                        legal_person=item.get("legalPersonName"),
                        registered_capital=item.get("regCapital"),
                        establishment_date=item.get("estiblishTime"),
                        status=item.get("regStatus"),
                        industry=item.get("industry"),
                        source=self.name,
                        source_url=f"https://www.tianyancha.com/company/{item.get('id', '')}",
                        relevance_score=self._calculate_relevance_score(
                            keyword, item.get("name", "")
                        )
                    )
                    companies.append(company)
                
                logger.info(
                    "tianyancha_search_success",
                    keyword=keyword,
                    count=len(companies)
                )
            else:
                logger.warning(
                    "tianyancha_search_api_error",
                    keyword=keyword,
                    error_code=data.get("error_code"),
                    error_msg=data.get("reason")
                )
                
        except httpx.HTTPStatusError as e:
            logger.error(
                "tianyancha_search_http_error",
                keyword=keyword,
                status_code=e.response.status_code,
                error=str(e)
            )
        except Exception as e:
            logger.error("tianyancha_search_error", keyword=keyword, error=str(e))
        
        return companies


class QccSource(BaseCompanySource):
    """企查查数据源"""
    
    API_BASE = "https://openapi.qcc.com"
    
    def __init__(self):
        super().__init__(name="企查查", priority=30)
        self.api_key = getattr(settings, 'QCC_API_KEY', None)
    
    def is_available(self) -> bool:
        # 检查API密钥是否存在
        available = bool(self.api_key)
        if not available:
            logger.debug("qcc_not_available", reason="api_key_not_configured")
        return available
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """使用企查查API搜索企业"""
        # API密钥检查
        if not self.api_key:
            logger.info("qcc_skip_no_api_key")
            return []
        
        if not self._client:
            await self.initialize()
        
        companies = []
        try:
            # 企查查搜索API
            search_url = f"{self.API_BASE}/dataService/eciSearchList"
            params = {
                "key": self.api_key,
                "searchKey": keyword,
                "pageSize": limit * 2,
                "pageIndex": 1
            }
            
            logger.info("qcc_search_start", keyword=keyword)
            
            response = await self._client.get(search_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("Status") == "200" and "Result" in data:
                items = data["Result"].get("Data", [])
                
                for item in items[:limit]:
                    company = CompanyInfo(
                        name=item.get("Name", "").strip(),
                        credit_code=item.get("CreditCode"),
                        legal_person=item.get("OperName"),
                        registered_capital=item.get("RegistCapi"),
                        establishment_date=item.get("StartDate"),
                        status=item.get("Status"),
                        industry=item.get("Industry", {}).get("Industry"),
                        source=self.name,
                        source_url=f"https://www.qcc.com/firm/{item.get('KeyNo', '')}",
                        relevance_score=self._calculate_relevance_score(
                            keyword, item.get("Name", "")
                        )
                    )
                    companies.append(company)
                
                logger.info(
                    "qcc_search_success",
                    keyword=keyword,
                    count=len(companies)
                )
            else:
                logger.warning(
                    "qcc_search_api_error",
                    keyword=keyword,
                    status=data.get("Status"),
                    message=data.get("Message")
                )
                
        except httpx.HTTPStatusError as e:
            logger.error(
                "qcc_search_http_error",
                keyword=keyword,
                status_code=e.response.status_code,
                error=str(e)
            )
        except Exception as e:
            logger.error("qcc_search_error", keyword=keyword, error=str(e))
        
        return companies


# =============================================================================
# 第2层：LLM搜索数据源
# =============================================================================

class LLMSearchSource(BaseCompanySource):
    """LLM搜索数据源 - 使用大模型的知识搜索企业信息"""
    
    def __init__(self):
        super().__init__(name="LLM搜索", priority=40)
    
    def is_available(self) -> bool:
        """检查是否有可用的LLM提供商"""
        try:
            providers = llm_factory.get_available_providers()
            # 过滤掉mock，检查是否有真实的提供商
            real_providers = [p for p in providers if p != 'mock']
            available = len(real_providers) > 0
            if available:
                logger.debug("llm_search_available", providers=real_providers)
            else:
                logger.debug("llm_search_not_available", 
                           reason="no_llm_provider_configured",
                           all_providers=providers)
            return available
        except Exception as e:
            logger.warning("llm_search_check_failed", error=str(e))
            return False
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """使用LLM搜索企业信息"""
        if not self.is_available():
            logger.info("llm_search_skip_no_provider")
            return []
        
        try:
            logger.info("llm_search_start", keyword=keyword)
            
            # 构建搜索提示
            system_prompt = """你是一个专业的中国企业工商信息查询助手，拥有丰富的企业数据知识库。

核心职责：
- 根据用户搜索的企业名称、品牌名或关键词，返回真实存在的企业工商注册信息
- 优先返回与搜索词最匹配的企业，包括该品牌的运营主体、母公司或关联企业

信息标准：
1. 企业名称：必须是完整的工商注册名称，包含省市前缀（如"深圳市"、"北京市"）
2. 统一社会信用代码：18位代码，如 91440300MA5D9K8C2A
3. 法定代表人：企业的法定代表人姓名
4. 注册资本：如"5000万人民币"、"100万美元"
5. 成立日期：格式 YYYY-MM-DD
6. 经营状态：存续、在业、注销、吊销、迁出等
7. 所属行业：如农业科技、互联网、批发零售等

数据质量要求：
- 只返回你确定真实存在的企业
- 不确定的字段填写null
- 优先填写能确认的核心字段（企业名称、经营状态）

输出格式：严格JSON格式"""

            user_prompt = f"""查询关键词：{keyword}

请搜索与"{keyword}"相关的企业，返回最多{limit}家企业的工商登记信息。

{{
    "companies": [
        {{
            "name": "企业完整工商注册名称（必须包含地区前缀，如查询'中农网'应返回'深圳市中农网有限公司'）",
            "credit_code": "18位统一社会信用代码（如果知道）",
            "legal_person": "法定代表人姓名（如果知道）",
            "registered_capital": "注册资本金额（如'5000万人民币'）",
            "establishment_date": "成立日期（格式YYYY-MM-DD）",
            "status": "经营状态（存续/在业/注销/吊销）",
            "industry": "所属行业（如'农业科技'、'互联网'）",
            "source": "信息来源说明"
        }}
    ]
}}

搜索策略：
1. 如果是品牌名或简称，返回运营该品牌的实际企业
2. 优先返回该关键词最知名的相关企业
3. 可以返回同名或相似名称的多家企业
4. 确保企业名称是完整的工商注册名称

示例：搜索"中农网"应至少包含"深圳市中农网有限公司"及其工商信息"""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # 调用LLM（给予更长的超时时间）
            response = await llm_factory.chat(messages, timeout=20.0)
            
            # 解析JSON响应
            try:
                # 尝试直接解析
                data = json.loads(response)
            except json.JSONDecodeError:
                # 尝试从Markdown代码块中提取
                json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response)
                if json_match:
                    data = json.loads(json_match.group(1))
                else:
                    # 尝试找到JSON对象
                    json_match = re.search(r'\{[\s\S]*"companies"[\s\S]*\}', response)
                    if json_match:
                        data = json.loads(json_match.group(0))
                    else:
                        raise ValueError("无法解析LLM响应")
            
            companies = []
            if data and "companies" in data:
                logger.info(
                    "llm_search_parsed",
                    keyword=keyword,
                    raw_companies=data["companies"][:limit]
                )
                
                for item in data["companies"][:limit]:
                    if not item.get("name"):
                        continue
                    
                    # 记录每个企业的详细信息
                    logger.debug(
                        "llm_company_item",
                        name=item.get("name"),
                        credit_code=item.get("credit_code"),
                        legal_person=item.get("legal_person"),
                        registered_capital=item.get("registered_capital"),
                        status=item.get("status"),
                        industry=item.get("industry")
                    )
                    
                    company = CompanyInfo(
                        name=item.get("name", "").strip(),
                        credit_code=item.get("credit_code"),
                        legal_person=item.get("legal_person"),
                        registered_capital=item.get("registered_capital"),
                        establishment_date=item.get("establishment_date"),
                        status=item.get("status"),
                        industry=item.get("industry"),
                        source=self.name,
                        source_url=None,
                        relevance_score=self._calculate_relevance_score(
                            keyword, item.get("name", "")
                        ) * 0.85  # LLM搜索结果稍微降低权重
                    )
                    companies.append(company)
            
            logger.info(
                "llm_search_success",
                keyword=keyword,
                count=len(companies)
            )
            
            return companies
            
        except Exception as e:
            logger.error("llm_search_error", keyword=keyword, error=str(e))
            return []


# =============================================================================
# 第3层：免费网页搜索数据源
# =============================================================================

class BaiduWebSearchSource(BaseCompanySource):
    """百度网页搜索数据源 - 增强版，支持获取完整企业名称"""
    
    SEARCH_BASE = "https://www.baidu.com/s"
    
    # 企业信息平台详情页URL模式
    ENTERPRISE_PLATFORMS = {
        "aiqicha.baidu.com": "爱企查",
        "qcc.com": "企查查",
        "tianyancha.com": "天眼查",
        "qixin.com": "启信宝",
        "www.qcc.com": "企查查",
        "www.tianyancha.com": "天眼查",
    }
    
    def __init__(self):
        super().__init__(name="百度网页搜索", priority=50)
        self._detail_enhancer = None
    
    def is_available(self) -> bool:
        # 网页搜索始终可用（不需要API密钥）
        return True
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """爬取百度搜索结果 - 增强版，优先获取完整企业名称"""
        if not self._client:
            await self.initialize()
        
        companies = []
        search_query = f"{keyword} 公司 工商信息"
        
        try:
            logger.info("baidu_web_search_start", keyword=keyword)
            
            params = {
                "wd": search_query,
                "rn": limit * 3,  # 多获取一些
                "ie": "utf-8"
            }
            
            response = await self._get_with_retry(
                self.SEARCH_BASE,
                params=params,
                timeout=8.0
            )
            
            html_content = response.text
            
            # 使用BeautifulSoup解析HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取搜索结果 - 包含详情页链接
            companies = await self._extract_companies_from_html(soup, keyword, html_content, limit)
            
            logger.info(
                "baidu_web_search_success",
                keyword=keyword,
                count=len(companies)
            )
            
        except Exception as e:
            logger.error("baidu_web_search_error", keyword=keyword, error=str(e))
        
        return companies
    
    # 常见的无效公司名称前缀/后缀，需要过滤
    INVALID_NAME_PREFIXES = [
        "后者为", "前者为", "该公司由", "公司由", "均为", "分别是",
        "包括", "以及", "及其", "还有", "如", "例如", "比如",
        "母公司为", "子公司为", "股东为", "投资人为", "法定代表人为",
        "法人为", "负责人为", "实控人为", "控制人为",
        "主要股东为", "以", "为", "由",
    ]

    INVALID_NAME_SUFFIXES = [
        "的", "是", "有", "为", "和", "与", "及", "等", "均"
    ]

    # 需要过滤的非企业名称模式（正则表达式）
    INVALID_NAME_PATTERNS = [
        r".*是干嘛的$",  # 问答类
        r".*怎么样$",  # 问答类
        r".*好不好$",  # 问答类
        r".*靠谱吗$",  # 问答类
        r".*公司信息$",  # 页面标题
        r".*竞品公司",  # 竞品信息
        r".*公司介绍",  # 介绍页面
        r".*如何$",  # 问答
        r"^太平洋电信-",  # 品牌页面
    ]

    def _is_valid_company_name(self, name: str) -> bool:
        """
        验证公司名称是否有效

        放宽验证规则以提高召回率，同时过滤明显无效的结果
        """
        if not name or len(name) < 4:  # 降低最小长度要求
            return False

        # 检查无效前缀
        for prefix in self.INVALID_NAME_PREFIXES:
            if name.startswith(prefix):
                return False

        # 检查无效后缀
        for suffix in self.INVALID_NAME_SUFFIXES:
            if name.endswith(suffix):
                return False
        
        # 放宽公司类型检查：包含任意公司相关关键词即可
        company_types = [
            "有限公司", "有限责任公司", "股份有限公司", "股份公司",
            "集团有限公司", "集团公司", "集团", "公司", "企业",
            # 英文公司类型
            "Inc", "Corp", "Ltd", "Limited", "LLC", "Co.",
        ]

        # 行业关键词（如果包含这些词，即使没有"公司"后缀也可能是有效企业名）
        industry_keywords = [
            "科技", "技术", "网络", "信息", "电子", "软件", "互联网",
            "智能", "数字", "云", "传媒", "文化", "教育", "金融",
            "投资", "咨询", "服务", "贸易", "物流", "医疗", "生物",
        ]

        has_company_type = any(ct in name for ct in company_types)
        has_industry = any(kw in name for kw in industry_keywords)

        # 至少满足一个条件
        if not has_company_type and not has_industry:
            return False

        # 检查无效名称模式
        for pattern in self.INVALID_NAME_PATTERNS:
            if re.match(pattern, name):
                return False

        return True
    
    async def _extract_companies_from_html(
        self, 
        soup: BeautifulSoup, 
        keyword: str, 
        html_content: str,
        limit: int
    ) -> List[CompanyInfo]:
        """从HTML中提取企业信息 - 增强版，支持从搜索结果卡片提取完整信息"""
        companies = []
        seen_names = set()
        
        # 首先尝试从搜索结果卡片提取（更可靠）
        result_cards = soup.select('.result, .c-container, [tpl]')
        
        for card in result_cards:
            if len(companies) >= limit:
                break
                
            try:
                # 提取标题和链接
                title_elem = card.select_one('h3 a, .t a, a[data-click]')
                if not title_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                href = title_elem.get('href', '')
                
                # 跳过广告和非企业结果
                if self._should_skip_result(title):
                    continue
                
                # 尝试从标题提取企业名称
                company_name = self._extract_company_name_from_title(title)
                if not company_name:
                    continue

                # 验证是否为有效的企业名称
                if not self._is_valid_company_name(company_name):
                    continue

                # 规范化名称
                normalized_name = self._normalize_company_name(company_name)
                
                # 去重检查
                if normalized_name in seen_names:
                    continue
                seen_names.add(normalized_name)
                
                # 提取摘要内容
                snippet_elem = card.select_one('.content-right_8Zs40, .c-abstract, [class*="abstract"], .content-wrapper')
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                
                # 提取工商信息
                legal_person = self._extract_legal_person(snippet)
                status = self._extract_status(snippet)
                capital = self._extract_capital(snippet)
                credit_code = self._extract_credit_code(snippet)
                
                # 判断是否为高可信度的企业信息平台链接
                source_platform = None
                for domain, platform_name in self.ENTERPRISE_PLATFORMS.items():
                    if domain in href:
                        source_platform = platform_name
                        break
                
                # 如果是企业信息平台链接，尝试获取完整企业名称
                full_name = None
                if source_platform and len(companies) < 3:  # 只处理前3个，避免过多请求
                    full_name = await self._try_get_full_name_from_detail_page(href, normalized_name)
                
                company = CompanyInfo(
                    name=full_name or normalized_name,
                    legal_person=legal_person,
                    registered_capital=capital,
                    status=status,
                    credit_code=credit_code,
                    source=f"{self.name}({source_platform})" if source_platform else self.name,
                    source_url=href if href.startswith('http') else f"https://www.baidu.com/s?wd={quote(normalized_name)}",
                    relevance_score=self._calculate_relevance_score(keyword, normalized_name) * 0.6,
                    matched_name=company_name  # 保留原始匹配名称
                )
                companies.append(company)
                
            except Exception as e:
                logger.debug("extract_card_failed", error=str(e))
                continue
        
        # 如果从卡片提取不足，退回到正则匹配
        if len(companies) < limit // 2:
            companies = await self._extract_from_regex(
                html_content, keyword, limit, seen_names, companies
            )
        
        return companies[:limit]
    
    def _should_skip_result(self, title: str) -> bool:
        """判断是否应该跳过该搜索结果"""
        skip_keywords = [
            "广告", "推广", "赞助商", "【", "】", "股票", "行情",
            "招聘", "求职", "找工作", "面试经验", "薪资待遇",
            "软件著作权", "作品著作权", "商标注册", "专利查询",
            "PDF", "招股说明书", "年度报告"
        ]
        title_lower = title.lower()
        return any(kw in title_lower for kw in skip_keywords)
    
    def _extract_company_name_from_title(self, title: str) -> Optional[str]:
        """从标题中提取企业名称"""
        if not title:
            return None
        
        # 移除常见后缀
        suffixes = [
            "_爱企查", "- 爱企查", "-爱企查",
            "_企查查", "- 企查查",
            "_天眼查", "- 天眼查",
            "_百度百科", "- 百度百科",
            "_启信宝", "- 启信宝",
            "公司简介", "企业信息", "工商信息",
            "怎么样", "好不好", "靠谱吗", "是干嘛的", "如何",
        ]
        
        name = title
        for suffix in suffixes:
            if suffix in name:
                name = name.split(suffix)[0].strip()
        
        # 验证是否是有效的企业名称
        if len(name) < 4 or len(name) > 50:
            return None
        
        return name
    
    def _normalize_company_name(self, name: str) -> str:
        """规范化企业名称"""
        # 清理前缀序号
        name = re.sub(r'^[\d\s,\.]+', '', name).strip()
        # 清理多余空格
        name = re.sub(r'\s+', '', name)
        return name
    
    async def _try_get_full_name_from_detail_page(
        self, 
        url: str, 
        fallback_name: str
    ) -> Optional[str]:
        """尝试从详情页获取完整企业名称"""
        try:
            # 只处理企业信息平台链接
            if not any(domain in url for domain in self.ENTERPRISE_PLATFORMS.keys()):
                return None
            
            # 设置短超时，避免影响搜索速度
            response = await self._client.get(url, timeout=5.0, follow_redirects=True)
            if response.status_code != 200:
                return None
            
            html = response.text
            
            # 使用正则提取完整企业名称（爱企查、天眼查、企查查等通用模式）
            # 模式1: title标签中的企业名称
            title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
            if title_match:
                title_name = title_match.group(1).strip()
                # 清理title中的后缀
                for sep in ['_', '-', '|', '—']:
                    if sep in title_name:
                        title_name = title_name.split(sep)[0].strip()
                if self._is_valid_company_name(title_name) and len(title_name) > len(fallback_name):
                    return title_name
            
            # 模式2: 页面中的企业全称标记
            full_name_patterns = [
                r'企业名称[：:]\s*<[^>]*>([^<]*(?:有限公司|有限责任公司|股份有限公司))',
                r'公司全称[：:]\s*<[^>]*>([^<]*(?:有限公司|有限责任公司|股份有限公司))',
                r'class="[^"]*company-name[^"]*"[^>]*>([^<]*(?:有限公司|有限责任公司|股份有限公司))',
                r'data-ent-name="([^"]*(?:有限公司|有限责任公司|股份有限公司))"',
            ]
            
            for pattern in full_name_patterns:
                match = re.search(pattern, html)
                if match:
                    full_name = match.group(1).strip()
                    if self._is_valid_company_name(full_name) and len(full_name) > len(fallback_name):
                        return full_name
            
            return None
            
        except Exception as e:
            logger.debug("get_full_name_failed", url=url, error=str(e))
            return None
    
    async def _extract_from_regex(
        self,
        html_content: str,
        keyword: str,
        limit: int,
        seen_names: Set[str],
        existing_companies: List[CompanyInfo]
    ) -> List[CompanyInfo]:
        """
        使用正则从HTML中提取企业名称（作为后备方案）
        
        改进：添加相关度检查，只保留与搜索关键词相关的企业
        """
        companies = existing_companies.copy()
        
        company_pattern = re.compile(
            r'([\u4e00-\u9fa5]{2,30}(?:有限公司|有限责任公司|股份有限公司|股份公司|集团有限公司))',
            re.UNICODE
        )
        
        matches = company_pattern.findall(html_content)
        
        for name in matches:
            if not self._is_valid_company_name(name):
                continue
            
            normalized = self._normalize_company_name(name)
            if normalized in seen_names or len(companies) >= limit:
                continue
            
            # 计算相关度分数
            relevance_score = self._calculate_relevance_score(keyword, normalized)
            
            # 过滤不相关的结果（相关度低于30分视为不相关）
            if relevance_score < 30.0:
                logger.debug(
                    "skipping_irrelevant_company_regex",
                    company=name,
                    keyword=keyword,
                    score=relevance_score
                )
                continue
            
            seen_names.add(normalized)
            
            snippet = self._extract_snippet_for_company(html_content, name)
            legal_person = self._extract_legal_person(snippet)
            status = self._extract_status(snippet)
            capital = self._extract_capital(snippet)
            credit_code = self._extract_credit_code(snippet)
            
            company = CompanyInfo(
                name=normalized,
                legal_person=legal_person,
                registered_capital=capital,
                status=status,
                credit_code=credit_code,
                source=self.name,
                source_url=f"https://www.baidu.com/s?wd={quote(normalized)}",
                relevance_score=relevance_score * 0.6
            )
            companies.append(company)
        
        return companies
    
    def _extract_credit_code(self, text: str) -> Optional[str]:
        """从文本中提取统一社会信用代码"""
        if not text:
            return None
        # 统一社会信用代码: 18位，由数字和大写字母组成（不含I、O、Z、S、V）
        pattern = r'[0-9A-HJ-NPQRTUWXY]{18}'
        match = re.search(pattern, text)
        if match:
            code = match.group(0)
            # 验证基本格式: 1位登记管理部门代码 + 1位机构类别代码 + 6位登记管理机关行政区划码 + 9位主体标识码 + 1位校验码
            if len(code) == 18 and code[0].isdigit() and code[1].isdigit():
                return code
        return None
    
    def _extract_snippet_for_company(self, html: str, company_name: str) -> str:
        """提取公司附近的文本片段"""
        # 查找公司名称附近的内容
        pattern = re.compile(
            re.escape(company_name) + r'.{0,200}',
            re.UNICODE | re.IGNORECASE
        )
        match = pattern.search(html)
        if match:
            # 清理HTML标签
            text = re.sub(r'<[^>]+>', '', match.group(0))
            return text
        return ""
    
    def _extract_legal_person(self, text: str) -> Optional[str]:
        """从文本中提取法定代表人"""
        if not text:
            return None
        patterns = [
            r'法定代表人[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'法人[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'代表人[：:]\s*([\u4e00-\u9fa5]{2,4})'
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return None
    
    def _extract_status(self, text: str) -> Optional[str]:
        """从文本中提取经营状态"""
        if not text:
            return None
        status_keywords = ["存续", "在业", "注销", "吊销", "迁出", "停业", "清算"]
        for status in status_keywords:
            if status in text:
                return status
        return None
    
    def _extract_capital(self, text: str) -> Optional[str]:
        """从文本中提取注册资本"""
        if not text:
            return None
        pattern = r'注册资本[：:]\s*([\d,]+(?:\.\d+)?\s*[万元亿元]+)'
        match = re.search(pattern, text)
        if match:
            return match.group(1)
        return None


class BingWebSearchSource(BaseCompanySource):
    """必应网页搜索数据源"""
    
    SEARCH_BASE = "https://www.bing.com/search"
    
    def __init__(self):
        super().__init__(name="必应网页搜索", priority=55)
    
    def is_available(self) -> bool:
        # 网页搜索始终可用
        return True
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """爬取必应搜索结果"""
        if not self._client:
            await self.initialize()
        
        companies = []
        search_query = f"{keyword} company information"
        
        try:
            logger.info("bing_web_search_start", keyword=keyword)
            
            params = {
                "q": search_query,
                "count": limit * 2,
                "setlang": "zh-CN"
            }
            
            headers = self._get_random_headers()
            headers["Referer"] = "https://www.bing.com/"
            
            response = await self._get_with_retry(
                self.SEARCH_BASE,
                params=params,
                headers=headers,
                timeout=8.0
            )
            
            html_content = response.text
            
            # 提取企业名称
            companies = self._extract_companies(html_content, keyword, limit)
            
            logger.info(
                "bing_web_search_success",
                keyword=keyword,
                count=len(companies)
            )
            
        except Exception as e:
            logger.error("bing_web_search_error", keyword=keyword, error=str(e))
        
        return companies
    
    def _extract_companies(self, html: str, keyword: str, limit: int) -> List[CompanyInfo]:
        """
        从必应搜索结果中提取企业信息
        
        改进：添加相关度检查，过滤不相关的结果
        """
        companies = []
        seen_names = set()
        
        # 匹配中英文企业名称
        patterns = [
            # 中文企业名称
            r'([\u4e00-\u9fa5]{2,30}(?:有限公司|有限责任公司|股份有限公司|股份公司|集团有限公司))',
            # 英文企业名称 (Corp, Inc, Ltd, etc.)
            r'([A-Z][a-zA-Z\s&]{2,50}(?:Corporation|Corp|Inc|Ltd|Limited|LLC))',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, html)
            for name in matches:
                if name in seen_names or len(companies) >= limit:
                    continue
                
                # 计算相关度分数
                relevance_score = self._calculate_relevance_score(keyword, name)
                
                # 过滤不相关的结果（相关度低于25分视为不相关）
                if relevance_score < 25.0:
                    logger.debug(
                        "bing_skipping_irrelevant_company",
                        company=name,
                        keyword=keyword,
                        score=relevance_score
                    )
                    continue
                
                seen_names.add(name)
                
                # 提取附近信息
                snippet = self._extract_snippet(html, name)
                
                company = CompanyInfo(
                    name=name,
                    source=self.name,
                    source_url=f"https://www.bing.com/search?q={quote(name)}",
                    relevance_score=relevance_score * 0.55
                )
                companies.append(company)
        
        return companies
    
    def _extract_snippet(self, html: str, name: str) -> str:
        """提取名称附近的文本"""
        pattern = re.compile(
            re.escape(name) + r'.{0,150}',
            re.UNICODE | re.IGNORECASE
        )
        match = pattern.search(html)
        if match:
            return re.sub(r'<[^>]+>', '', match.group(0))
        return ""


class SogouWebSearchSource(BaseCompanySource):
    """搜狗网页搜索数据源 - 搜索微信和知乎内容"""
    
    SEARCH_BASE = "https://www.sogou.com/web"
    WECHIN_BASE = "https://weixin.sogou.com/weixin"
    
    def __init__(self):
        super().__init__(name="搜狗网页搜索", priority=60)
    
    def is_available(self) -> bool:
        return True
    
    async def search(self, keyword: str, limit: int = 10) -> List[CompanyInfo]:
        """爬取搜狗搜索结果"""
        if not self._client:
            await self.initialize()
        
        companies = []
        
        try:
            logger.info("sogou_web_search_start", keyword=keyword)
            
            # 搜索搜狗网页
            web_results = await self._search_web(keyword, limit)
            companies.extend(web_results)
            
            # 搜索搜狗微信（企业公众号）
            wechat_results = await self._search_wechat(keyword, limit)
            companies.extend(wechat_results)
            
            logger.info(
                "sogou_web_search_success",
                keyword=keyword,
                count=len(companies)
            )
            
        except Exception as e:
            logger.error("sogou_web_search_error", keyword=keyword, error=str(e))
        
        return companies[:limit]
    
    async def _search_web(self, keyword: str, limit: int) -> List[CompanyInfo]:
        """
        搜狗网页搜索
        
        改进：添加相关度检查，过滤不相关的结果
        """
        companies = []
        
        try:
            params = {
                "query": f"{keyword} 公司",
                "page": 1
            }
            
            headers = self._get_random_headers()
            headers["Referer"] = "https://www.sogou.com/"
            
            response = await self._get_with_retry(
                self.SEARCH_BASE,
                params=params,
                headers=headers,
                timeout=8.0
            )
            
            html_content = response.text
            
            # 提取企业名称
            company_pattern = re.compile(
                r'([\u4e00-\u9fa5]{2,30}(?:有限公司|有限责任公司|股份有限公司|股份公司))',
                re.UNICODE
            )
            
            seen_names = set()
            matches = company_pattern.findall(html_content)
            
            for name in matches:
                if name in seen_names or len(companies) >= limit:
                    continue
                
                # 计算相关度分数
                relevance_score = self._calculate_relevance_score(keyword, name)
                
                # 过滤不相关的结果（相关度低于25分视为不相关）
                if relevance_score < 25.0:
                    logger.debug(
                        "sogou_skipping_irrelevant_company",
                        company=name,
                        keyword=keyword,
                        score=relevance_score
                    )
                    continue
                
                seen_names.add(name)
                
                company = CompanyInfo(
                    name=name,
                    source=self.name,
                    source_url=f"https://www.sogou.com/web?query={quote(name)}",
                    relevance_score=relevance_score * 0.5
                )
                companies.append(company)
                
        except Exception as e:
            logger.warning("sogou_web_search_error", error=str(e))
        
        return companies
    
    async def _search_wechat(self, keyword: str, limit: int) -> List[CompanyInfo]:
        """
        搜狗微信搜索 - 查找企业公众号
        
        改进：添加相关度检查，过滤不相关的结果
        """
        companies = []
        
        try:
            params = {
                "type": 1,  # 搜索公众号
                "query": keyword,
                "page": 1
            }
            
            headers = self._get_random_headers()
            headers["Referer"] = "https://weixin.sogou.com/"
            
            response = await self._get_with_retry(
                self.WECHIN_BASE,
                params=params,
                headers=headers,
                timeout=8.0
            )
            
            html_content = response.text
            
            # 从微信公众号内容提取企业名称
            company_pattern = re.compile(
                r'([\u4e00-\u9fa5]{2,25}(?:有限公司|科技|集团|企业))',
                re.UNICODE
            )
            
            seen_names = set()
            matches = company_pattern.findall(html_content)
            
            for name in matches:
                if name in seen_names or len(companies) >= limit:
                    continue
                
                # 计算相关度分数
                relevance_score = self._calculate_relevance_score(keyword, name)
                
                # 过滤不相关的结果（相关度低于25分视为不相关）
                if relevance_score < 25.0:
                    logger.debug(
                        "sogou_wechat_skipping_irrelevant",
                        company=name,
                        keyword=keyword,
                        score=relevance_score
                    )
                    continue
                
                seen_names.add(name)
                
                company = CompanyInfo(
                    name=name,
                    source=f"{self.name}(微信)",
                    relevance_score=relevance_score * 0.5
                )
                companies.append(company)
                
        except Exception as e:
            logger.warning("sogou_wechat_search_error", error=str(e))
        
        return companies


# =============================================================================
# 企业详情增强器 - 从百科页面获取完整信息
# =============================================================================

class CompanyDetailEnhancer:
    """
    企业详情增强器
    
    从百度百科、搜狗百科等页面抓取企业详细信息，
    并使用 LLM 解析和结构化内容。
    """
    
    # 百科页面模式
    BAIKE_PATTERNS = {
        "baidu_baike": "https://baike.baidu.com/item/{name}",
        "sogou_baike": "https://baike.sogou.com/v{id}.htm",
    }
    
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._initialized = False
    
    async def initialize(self):
        """初始化HTTP客户端"""
        if not self._client:
            self._client = httpx.AsyncClient(
                timeout=15.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                    "Sec-Fetch-Dest": "document",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Site": "none",
                    "Sec-Fetch-User": "?1",
                    "Sec-CH-UA": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
                    "Sec-CH-UA-Mobile": "?0",
                    "Sec-CH-UA-Platform": '"Windows"',
                }
            )
        self._initialized = True
    
    async def close(self):
        """关闭资源"""
        if self._client:
            await self._client.aclose()
            self._client = None
    
    async def enhance_company_info(
        self, 
        company: CompanyInfo,
        use_llm: bool = True
    ) -> CompanyInfo:
        """
        增强企业信息
        
        尝试从百科页面获取更详细的企业信息
        """
        if not self._initialized:
            await self.initialize()
        
        try:
            # 1. 尝试搜索百度百科
            baike_content = await self._fetch_baidu_baike(company.name)
            
            if baike_content:
                # 2. 使用 LLM 解析内容
                if use_llm and llm_factory.get_available_providers():
                    enhanced_info = await self._parse_with_llm(company.name, baike_content)
                    if enhanced_info:
                        company = self._merge_enhanced_info(company, enhanced_info)
                        company.source = f"{company.source}, 百度百科"
                else:
                    # 3. 使用规则解析
                    enhanced_info = self._parse_with_rules(baike_content)
                    if enhanced_info:
                        company = self._merge_enhanced_info(company, enhanced_info)
                        company.source = f"{company.source}, 百度百科"
            
            return company
            
        except Exception as e:
            logger.warning("enhance_company_failed", name=company.name, error=str(e))
            return company
    
    async def _fetch_baidu_baike(self, company_name: str) -> Optional[str]:
        """获取百度百科页面内容"""
        try:
            # 搜索百度百科
            search_url = f"https://baike.baidu.com/search?word={quote(company_name)}"
            
            response = await self._client.get(search_url)
            if response.status_code != 200:
                return None
            
            final_url = str(response.url)
            html = response.text
            
            # 检查是否直接跳转到词条页面
            if "/item/" not in final_url:
                # 需要从搜索结果中提取词条链接
                soup = BeautifulSoup(html, 'html.parser')
                item_link = soup.select_one('a[href*="/item/"]')
                if not item_link:
                    return None
                
                item_url = item_link.get('href')
                if not item_url.startswith('http'):
                    item_url = f"https://baike.baidu.com{item_url}"
                
                response = await self._client.get(item_url)
                if response.status_code != 200:
                    return None
                html = response.text
            
            # 提取正文内容
            soup = BeautifulSoup(html, 'html.parser')
            
            # 移除脚本和样式
            for tag in soup(['script', 'style', 'nav', 'header', 'footer']):
                tag.decompose()
            
            # 提取主要内容区域
            content_area = soup.select_one('.main-content, .lemma-summary, .J-lemma-content')
            if content_area:
                text = content_area.get_text(separator='\n', strip=True)
            else:
                # 回退到全文提取
                text = soup.get_text(separator='\n', strip=True)
            
            # 尝试提取百科中的完整企业名称（通常在基本信息表格中）
            full_name = self._extract_full_name_from_baike(soup, html)
            if full_name:
                # 将完整名称添加到内容开头
                text = f"【企业全称】{full_name}\n\n{text}"
            
            # 限制长度
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            return '\n'.join(lines[:200])
            
        except Exception as e:
            logger.debug("fetch_baike_failed", company=company_name, error=str(e))
            return None
    
    def _extract_full_name_from_baike(self, soup: BeautifulSoup, html: str) -> Optional[str]:
        """从百科页面提取完整企业名称"""
        try:
            # 方法1: 查找基本信息表格中的"公司名称"或"企业名称"
            info_table = soup.select_one('.basic-info, .lemmaWgt-baseInfo, .basicInfo-item')
            if info_table:
                rows = info_table.select('.basicInfo-item, tr, dl')
                for row in rows:
                    text = row.get_text(strip=True)
                    if '公司名称' in text or '企业名称' in text or '全称' in text:
                        # 提取值部分
                        value_match = re.search(r'(?:公司名称|企业名称|全称)[：:]\s*([^\n]+)', text)
                        if value_match:
                            name = value_match.group(1).strip()
                            if '有限公司' in name or '公司' in name:
                                return name
            
            # 方法2: 从title中提取
            title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
            if title_match:
                title_name = title_match.group(1).strip()
                # 清理title中的"_百度百科"等后缀
                for suffix in ['_百度百科', ' - 百度百科', '| 百度百科']:
                    if suffix in title_name:
                        title_name = title_name.split(suffix)[0].strip()
                return title_name
            
            # 方法3: 从页面中的strong标签查找
            for strong in soup.find_all('strong'):
                text = strong.get_text(strip=True)
                if ('全称' in text or '名称' in text) and strong.find_next_sibling():
                    next_text = strong.find_next_sibling().get_text(strip=True)
                    if '有限公司' in next_text:
                        return next_text
            
            return None
        except Exception:
            return None
    
    async def _parse_with_llm(
        self, 
        company_name: str, 
        content: str
    ) -> Optional[Dict[str, Any]]:
        """使用 LLM 解析百科内容"""
        try:
            system_prompt = """你是一个企业信息提取专家。请从提供的百科内容中提取企业的工商信息。

只提取明确出现在文本中的信息，不要编造或猜测。
如果某项信息在文本中没有找到，返回 null。

请以 JSON 格式返回："""

            user_prompt = f"""从以下关于"{company_name}"的百科内容中提取企业信息：

{content[:3000]}

请返回JSON格式：
{{
    "full_name": "企业完整名称（包含地区前缀，如'深圳市中农网有限公司'）",
    "credit_code": "统一社会信用代码",
    "legal_person": "法定代表人",
    "registered_capital": "注册资本",
    "establishment_date": "成立日期",
    "status": "经营状态",
    "industry": "所属行业",
    "address": "注册地址",
    "description": "企业简介（50字以内）"
}}

注意：只填写在文本中明确出现的信息，没有的填 null。"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await llm_factory.chat(messages, timeout=15.0)
            
            # 解析JSON
            if response:
                # 提取JSON部分
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    return json.loads(json_match.group())
            
            return None
            
        except Exception as e:
            logger.debug("llm_parse_failed", company=company_name, error=str(e))
            return None
    
    def _parse_with_rules(self, content: str) -> Dict[str, Any]:
        """使用规则解析百科内容"""
        info = {}
        
        # 提取完整企业名称（由_fetch_baidu_baike添加的标记）
        full_name_match = re.search(r'【企业全称】\s*([^\n]+)', content)
        if full_name_match:
            full_name = full_name_match.group(1).strip()
            if '有限公司' in full_name or '公司' in full_name:
                info['full_name'] = full_name
        
        # 如果未找到标记，尝试其他方式提取公司名称
        if 'full_name' not in info:
            name_patterns = [
                r'公司名称[：:]\s*([^\n,，。]+(?:有限公司|有限责任公司|股份有限公司))',
                r'企业名称[：:]\s*([^\n,，。]+(?:有限公司|有限责任公司|股份有限公司))',
                r'(?:公司|企业)全称[：:]\s*([^\n,，。]+(?:有限公司|有限责任公司|股份有限公司))',
            ]
            for pattern in name_patterns:
                match = re.search(pattern, content)
                if match:
                    info['full_name'] = match.group(1).strip()
                    break
        
        # 法定代表人
        patterns_legal = [
            r'法定代表人[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'法人[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'董事长[：:]\s*([\u4e00-\u9fa5]{2,4})',
        ]
        for pattern in patterns_legal:
            match = re.search(pattern, content)
            if match:
                info['legal_person'] = match.group(1)
                break
        
        # 注册资本
        patterns_capital = [
            r'注册资本[：:]\s*([\d,\.]+\s*(?:万|亿)?(?:元|人民币|美元)?)',
            r'注册资金[：:]\s*([\d,\.]+\s*(?:万|亿)?(?:元|人民币|美元)?)',
        ]
        for pattern in patterns_capital:
            match = re.search(pattern, content)
            if match:
                info['registered_capital'] = match.group(1)
                break
        
        # 成立日期
        patterns_date = [
            r'成立(?:日期|时间)[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]?\d{0,2}日?)',
            r'(\d{4})年(?:\d{1,2}月)?(?:\d{1,2}日)?成立',
        ]
        for pattern in patterns_date:
            match = re.search(pattern, content)
            if match:
                info['establishment_date'] = match.group(1)
                break
        
        # 统一社会信用代码
        credit_pattern = r'(?:统一社会信用代码|信用代码)[：:]\s*([0-9A-Z]{18})'
        match = re.search(credit_pattern, content)
        if match:
            info['credit_code'] = match.group(1)
        
        # 经营状态
        status_patterns = [
            r'经营状态[：:]\s*(存续|在营|开业|注销|吊销)',
            r'状态[：:]\s*(存续|在营|开业|注销|吊销)',
        ]
        for pattern in status_patterns:
            match = re.search(pattern, content)
            if match:
                info['status'] = match.group(1)
                break
        
        return info
    
    def _merge_enhanced_info(
        self, 
        company: CompanyInfo, 
        enhanced: Dict[str, Any]
    ) -> CompanyInfo:
        """合并增强信息到企业对象 - 优先使用完整企业名称"""
        # 如果百科有完整名称，更新（优先使用包含"有限公司"等后缀的完整名称）
        if enhanced.get('full_name'):
            full_name = enhanced['full_name']
            current_name = company.name
            
            # 判断是否应该更新名称
            should_update = False
            
            # 情况1: 完整名称明显更长（可能包含地区前缀）
            if len(full_name) > len(current_name) + 3:
                should_update = True
            
            # 情况2: 当前名称不完整（没有公司类型后缀），但完整名称有
            has_company_suffix = any(suffix in full_name for suffix in ['有限公司', '有限责任公司', '股份有限公司'])
            current_has_suffix = any(suffix in current_name for suffix in ['有限公司', '有限责任公司', '股份有限公司'])
            
            if has_company_suffix and not current_has_suffix:
                should_update = True
            
            # 情况3: 完整名称包含当前名称（当前可能是简称）
            if current_name in full_name and len(full_name) > len(current_name):
                should_update = True
            
            if should_update:
                logger.debug(
                    "updating_company_name",
                    old_name=current_name,
                    new_name=full_name,
                    source=company.source
                )
                company.name = full_name
        
        # 填充缺失字段
        if not company.credit_code and enhanced.get('credit_code'):
            company.credit_code = enhanced['credit_code']
        if not company.legal_person and enhanced.get('legal_person'):
            company.legal_person = enhanced['legal_person']
        if not company.registered_capital and enhanced.get('registered_capital'):
            company.registered_capital = enhanced['registered_capital']
        if not company.establishment_date and enhanced.get('establishment_date'):
            company.establishment_date = enhanced['establishment_date']
        if not company.status and enhanced.get('status'):
            company.status = enhanced['status']
        if not company.industry and enhanced.get('industry'):
            company.industry = enhanced['industry']
        
        return company


# =============================================================================
# 企业搜索服务主类
# =============================================================================

class CompanySearchService:
    """
    企业搜索服务
    
    多层级搜索策略：
    1. 并行查询所有有密钥的官方API
    2. 同时启动LLM搜索
    3. 同时启动多个免费网页搜索
    4. 设置超时保护
    5. 合并、去重、排序结果
    """
    
    def __init__(self, cache_ttl_seconds: int = 1800):
        """
        初始化搜索服务
        
        Args:
            cache_ttl_seconds: 缓存过期时间（秒），默认30分钟
        """
        self.cache = CacheManager(ttl_seconds=cache_ttl_seconds)
        
        # 初始化企业详情增强器
        self.detail_enhancer = CompanyDetailEnhancer()
        
        # 初始化所有数据源
        self.sources: List[BaseCompanySource] = [
            # 第1层：官方API
            AichachaSource(),
            TianyanchaSource(),
            QccSource(),
            # 第2层：LLM搜索
            LLMSearchSource(),
            # 第3层：免费网页搜索
            BaiduWebSearchSource(),
            BingWebSearchSource(),
            SogouWebSearchSource(),
        ]
        
        self._initialized = False
        self._init_lock = asyncio.Lock()
        
        logger.info(
            "company_search_service_initialized",
            sources=[s.name for s in self.sources],
            cache_ttl=cache_ttl_seconds
        )
    
    async def initialize(self):
        """初始化所有数据源"""
        if self._initialized:
            return
        
        async with self._init_lock:
            if self._initialized:
                return
            
            # 服务启动时清除内存缓存，确保使用最新代码逻辑
            try:
                cleared_count = await self.cache.clear_all()
                if cleared_count > 0:
                    logger.info("company_search_cache_cleared_on_startup", count=cleared_count)
            except Exception as e:
                logger.warning("cache_clear_on_startup_failed", error=str(e))
            
            # 初始化企业全称解析器
            try:
                await company_name_resolver.initialize()
                logger.info("company_name_resolver_initialized")
            except Exception as e:
                logger.warning("company_name_resolver_init_failed", error=str(e))
            
            # 初始化详情增强器
            try:
                await self.detail_enhancer.initialize()
                logger.info("detail_enhancer_initialized")
            except Exception as e:
                logger.warning("detail_enhancer_init_failed", error=str(e))
            
            for source in self.sources:
                try:
                    if source.is_available():
                        await source.initialize()
                        logger.info("source_initialized", source=source.name)
                    else:
                        logger.info("source_skipped_not_available", source=source.name)
                        source.enabled = False
                except Exception as e:
                    logger.error(
                        "source_init_failed",
                        source=source.name,
                        error=str(e)
                    )
                    source.enabled = False
            
            self._initialized = True
    
    async def close(self):
        """关闭所有数据源"""
        for source in self.sources:
            try:
                await source.close()
                logger.info("source_closed", source=source.name)
            except Exception as e:
                logger.error("source_close_error", source=source.name, error=str(e))
        
        # 关闭解析器和增强器
        try:
            await company_name_resolver.close()
        except Exception as e:
            logger.debug("resolver_close_error", error=str(e))
        
        try:
            await self.detail_enhancer.close()
        except Exception as e:
            logger.debug("enhancer_close_error", error=str(e))
        
        self._initialized = False
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    async def search(
        self,
        keyword: str,
        limit: int = 10,
        use_cache: bool = True,
        sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        执行企业模糊搜索
        
        Args:
            keyword: 搜索关键词
            limit: 返回结果数量限制
            use_cache: 是否使用缓存
            sources: 指定使用的数据源名称列表，None表示使用所有可用源
            
        Returns:
            包含搜索结果的字典
        """
        if not keyword or len(keyword.strip()) < 2:
            return {
                "keyword": keyword,
                "total": 0,
                "companies": [],
                "sources_used": [],
                "message": "搜索关键词至少需要2个字符"
            }
        
        keyword = keyword.strip()
        
        # 检查缓存
        if use_cache:
            cache_params = {"keyword": keyword, "limit": limit, "sources": sources}
            cached_result = await self.cache.get("company_search", cache_params)
            if cached_result:
                return cached_result
        
        # 确保已初始化
        await self.initialize()
        
        # 获取活跃的数据源
        active_sources = self._get_active_sources(sources)
        
        logger.info(
            "company_search_start",
            keyword=keyword,
            limit=limit,
            sources=[s.name for s in active_sources]
        )
        
        # 并行执行所有搜索，每个源有独立的超时控制
        # LLM 搜索需要更长超时（25秒），其他源 8 秒
        search_tasks = [
            self._search_with_timeout(
                source, 
                keyword, 
                limit * 2, 
                timeout=25.0 if "LLM" in source.name else 8.0
            )
            for source in active_sources
        ]
        
        results = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        # 合并结果
        all_companies: List[CompanyInfo] = []
        sources_used: List[str] = []
        source_results: Dict[str, int] = {}
        
        for source, result in zip(active_sources, results):
            if isinstance(result, Exception):
                logger.error(
                    "source_search_failed",
                    source=source.name,
                    error=str(result)
                )
            elif result:
                all_companies.extend(result)
                sources_used.append(source.name)
                source_results[source.name] = len(result)
        
        # 去重和排序
        merged_companies = self._merge_and_deduplicate(all_companies)
        
        # 过滤低相关度的结果（相关度低于30分的视为不相关）
        filtered_companies = self._filter_by_relevance(merged_companies, keyword, min_score=30.0)
        
        sorted_companies = self._sort_by_relevance(filtered_companies, keyword)
        
        # 限制返回数量
        final_companies = sorted_companies[:limit]
        
        # 解析企业完整名称（对简称进行补全）
        if final_companies:
            final_companies = await self._resolve_company_full_names(final_companies, keyword)
        
        # 增强企业信息（从百科等获取更完整信息）
        if final_companies:
            final_companies = await self._enhance_companies_info(final_companies)
        
        # 如果没有结果，返回提示信息
        if not final_companies:
            result = {
                "keyword": keyword,
                "total": 0,
                "companies": [],
                "sources_used": sources_used,
                "source_results": source_results,
                "message": "未找到相关企业，建议：\n1. 尝试使用企业完整名称\n2. 检查关键词拼写\n3. 使用企业简称或品牌名"
            }
            
            # 写入缓存
            if use_cache:
                await self.cache.set("company_search", cache_params, result)
            
            logger.info(
                "company_search_no_results",
                keyword=keyword,
                sources_checked=len(active_sources)
            )
            
            return result
        
        # 构建响应（带数据验证）
        companies_with_validation = [c.to_dict_with_validation() for c in final_companies]
        
        # 计算整体数据质量
        avg_trust_level = sum(
            c.get("_trust_level", 0.5) for c in companies_with_validation
        ) / len(companies_with_validation) if companies_with_validation else 0
        
        result = {
            "keyword": keyword,
            "total": len(final_companies),
            "companies": companies_with_validation,
            "sources_used": sources_used,
            "source_results": source_results,
            "data_quality": {
                "avg_trust_level": round(avg_trust_level, 2),
                "validation_enabled": True,
                "data_labels": list(set(
                    c.get("_label", {}).get("type", "unverified") 
                    for c in companies_with_validation
                ))
            }
        }
        
        # 写入缓存
        if use_cache:
            await self.cache.set("company_search", cache_params, result)
        
        logger.info(
            "company_search_complete",
            keyword=keyword,
            total_found=len(merged_companies),
            returned=len(final_companies),
            sources=sources_used,
            source_results=source_results
        )
        
        return result
    
    def _get_active_sources(self, source_names: Optional[List[str]] = None) -> List[BaseCompanySource]:
        """获取活跃的数据源列表"""
        if source_names:
            # 按指定名称筛选
            return [
                s for s in self.sources
                if s.name in source_names and s.enabled and s.is_available()
            ]
        else:
            # 返回所有可用源
            return [
                s for s in self.sources
                if s.enabled and s.is_available()
            ]
    
    async def _search_with_timeout(
        self, 
        source: BaseCompanySource, 
        keyword: str, 
        limit: int,
        timeout: float = 6.0
    ) -> List[CompanyInfo]:
        """带超时的数据源搜索"""
        try:
            return await asyncio.wait_for(
                source.search(keyword, limit),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.warning(
                "source_search_timeout",
                source=source.name,
                keyword=keyword,
                timeout=timeout
            )
            return []
        except Exception as e:
            logger.error(
                "source_search_exception",
                source=source.name,
                keyword=keyword,
                error=str(e)
            )
            return []
    
    async def _enhance_companies_info(
        self, 
        companies: List[CompanyInfo],
        max_enhance: int = 5
    ) -> List[CompanyInfo]:
        """
        增强企业信息
        
        对信息不完整的企业，尝试从百科等来源获取更详细的信息。
        
        Args:
            companies: 企业列表
            max_enhance: 最多增强的企业数量（避免过多请求导致延迟）
        """
        # 找出信息不完整的企业
        incomplete_companies = [
            c for c in companies 
            if not c.credit_code or not c.legal_person or not c.registered_capital
        ][:max_enhance]
        
        if not incomplete_companies:
            return companies
        
        logger.info(
            "enhancing_company_info",
            count=len(incomplete_companies),
            companies=[c.name for c in incomplete_companies]
        )
        
        # 并行增强（每个有独立超时）
        enhance_tasks = [
            self._enhance_with_timeout(c, timeout=8.0)
            for c in incomplete_companies
        ]
        
        enhanced_results = await asyncio.gather(*enhance_tasks, return_exceptions=True)
        
        # 更新结果
        enhanced_map = {}
        for original, result in zip(incomplete_companies, enhanced_results):
            if isinstance(result, CompanyInfo):
                enhanced_map[original.get_unique_key()] = result
            elif isinstance(result, Exception):
                logger.debug("enhance_failed", company=original.name, error=str(result))
        
        # 替换增强后的企业信息
        final_companies = []
        for company in companies:
            key = company.get_unique_key()
            if key in enhanced_map:
                final_companies.append(enhanced_map[key])
            else:
                final_companies.append(company)
        
        logger.info("enhance_complete", enhanced_count=len(enhanced_map))
        
        return final_companies
    
    async def _enhance_with_timeout(
        self, 
        company: CompanyInfo, 
        timeout: float = 8.0
    ) -> CompanyInfo:
        """带超时的企业信息增强"""
        try:
            return await asyncio.wait_for(
                self.detail_enhancer.enhance_company_info(company),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.debug("enhance_timeout", company=company.name)
            return company
        except Exception as e:
            logger.debug("enhance_error", company=company.name, error=str(e))
            return company
    
    async def _resolve_company_full_names(
        self, 
        companies: List[CompanyInfo],
        keyword: str,
        max_resolve: int = 3
    ) -> List[CompanyInfo]:
        """
        解析企业完整名称
        
        对于可能是简称的企业名称，尝试从多个数据源获取完整工商注册名称。
        只对前N个最相关的结果进行解析，避免过多请求。
        
        Args:
            companies: 企业列表
            keyword: 搜索关键词（用于判断是否需要解析）
            max_resolve: 最多解析的企业数量
        """
        # 找出需要解析名称的企业
        to_resolve = []
        for i, company in enumerate(companies):
            if i >= max_resolve:
                break
            
            name = company.name
            
            # 检查是否需要解析
            needs_resolve = False
            
            # 情况1: 搜索词是企业名称的一部分（可能是全称包含简称）
            if keyword.lower() in name.lower() and len(name) <= len(keyword) + 5:
                needs_resolve = True
            
            # 情况2: 名称没有完整的公司后缀
            has_full_suffix = any(suffix in name for suffix in 
                                  ['有限责任公司', '股份有限公司', '有限公司'])
            if not has_full_suffix:
                needs_resolve = True
            
            # 情况3: 名称过短（可能是简称）
            if len(name) < 10:
                needs_resolve = True
            
            if needs_resolve:
                to_resolve.append((i, company))
        
        if not to_resolve:
            return companies
        
        logger.info(
            "resolving_company_names",
            count=len(to_resolve),
            companies=[c.name for _, c in to_resolve]
        )
        
        # 并行解析名称
        resolve_tasks = [
            self._resolve_single_company_name(company)
            for _, company in to_resolve
        ]
        
        resolved_results = await asyncio.gather(*resolve_tasks, return_exceptions=True)
        
        # 更新解析后的名称
        for (index, original_company), result in zip(to_resolve, resolved_results):
            if isinstance(result, Exception):
                logger.debug("resolve_name_failed", company=original_company.name, error=str(result))
                continue
            
            if result and result != original_company.name:
                # 记录原始匹配名称
                original_company.matched_name = original_company.name
                # 更新为完整名称
                original_company.name = result
                logger.debug(
                    "company_name_resolved",
                    original=original_company.matched_name,
                    resolved=result
                )
        
        return companies
    
    async def _resolve_single_company_name(self, company: CompanyInfo) -> str:
        """解析单个企业的完整名称"""
        try:
            # 优先使用企业全称解析器
            full_name = await company_name_resolver.resolve_full_name(company.name)
            
            if full_name and full_name != company.name:
                return full_name
            
            # 如果解析器没有找到，且原始公司有详情页链接，尝试从详情页获取
            if company.source_url and any(domain in company.source_url 
                                          for domain in ['aiqicha', 'qcc', 'tianyancha']):
                full_name_from_url = await self._try_get_full_name_from_url(company.source_url)
                if full_name_from_url:
                    return full_name_from_url
            
            return company.name
            
        except Exception as e:
            logger.debug("resolve_single_name_failed", company=company.name, error=str(e))
            return company.name
    
    async def _try_get_full_name_from_url(self, url: str) -> Optional[str]:
        """尝试从详情页URL获取完整企业名称"""
        try:
            # 只处理已知的企业信息平台
            if not any(domain in url for domain in ['aiqicha', 'qcc', 'tianyancha', 'qixin']):
                return None
            
            response = await self._client.get(url, timeout=5.0, follow_redirects=True)
            if response.status_code != 200:
                return None
            
            html = response.text
            
            # 从title提取
            title_match = re.search(r'<title>([^<]*(?:有限公司|有限责任公司|股份有限公司)[^<]*)</title>', html)
            if title_match:
                title = title_match.group(1).strip()
                for suffix in ['_爱企查', ' - 爱企查', '_企查查', ' - 企查查', 
                              '_天眼查', ' - 天眼查', '_百度百科', ' - 百度百科']:
                    if suffix in title:
                        title = title.split(suffix)[0].strip()
                if self._is_valid_full_company_name(title):
                    return title
            
            return None
            
        except Exception as e:
            logger.debug("get_full_name_from_url_failed", url=url, error=str(e))
            return None
    
    def _is_valid_full_company_name(self, name: str) -> bool:
        """验证是否是有效的完整企业名称"""
        if not name or len(name) < 6 or len(name) > 100:
            return False
        
        # 必须包含公司后缀
        if not any(suffix in name for suffix in ['有限公司', '有限责任公司', '股份有限公司']):
            return False
        
        # 排除明显的非企业名称
        invalid_keywords = ['广告', '推广', '搜索结果', '网站首页', '登录', '注册']
        if any(kw in name for kw in invalid_keywords):
            return False
        
        return True
    
    def _merge_and_deduplicate(self, companies: List[CompanyInfo]) -> List[CompanyInfo]:
        """
        合并结果并去重
        
        去重策略：
        1. 统一社会信用代码相同 → 同一企业
        2. 规范化名称相似度 > 90% → 同一企业
        
        合并时会选择信息最完整的一条记录
        """
        merged: Dict[str, CompanyInfo] = {}
        
        for company in companies:
            key = company.get_unique_key()
            
            # 检查是否已存在相似企业
            is_duplicate = False
            for existing_key, existing in merged.items():
                if self._is_same_company(company, existing):
                    # 是同一企业，合并信息
                    self._merge_company_info(existing, company)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                if key not in merged:
                    merged[key] = company
                else:
                    # 已存在相同key，合并信息
                    self._merge_company_info(merged[key], company)
        
        return list(merged.values())
    
    def _is_same_company(self, c1: CompanyInfo, c2: CompanyInfo) -> bool:
        """判断两个企业信息是否指向同一企业"""
        # 1. 统一社会信用代码相同
        if c1.credit_code and c2.credit_code:
            return c1.credit_code == c2.credit_code
        
        # 2. 名称相似度检查
        name1 = self._normalize_name(c1.name)
        name2 = self._normalize_name(c2.name)
        
        # 完全匹配
        if name1 == name2:
            return True
        
        # 一个包含另一个
        if name1 in name2 or name2 in name1:
            return True
        
        # 相似度计算（简化版）
        similarity = self._calculate_name_similarity(name1, name2)
        return similarity > 0.85
    
    def _normalize_name(self, name: str) -> str:
        """规范化企业名称"""
        # 移除常见后缀和空格
        suffixes = ['有限公司', '有限责任公司', '股份有限公司', '股份公司', '集团有限公司', '集团']
        normalized = name.strip().lower()
        for suffix in suffixes:
            normalized = normalized.replace(suffix, '')
        return normalized.strip()
    
    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """计算两个名称的相似度（0-1）"""
        if not name1 or not name2:
            return 0.0
        
        # 使用集合计算Jaccard相似度
        set1 = set(name1)
        set2 = set(name2)
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def _merge_company_info(self, existing: CompanyInfo, new: CompanyInfo):
        """合并两个企业信息，保留更完整的数据"""
        existing_score = self._calculate_completeness_score(existing)
        new_score = self._calculate_completeness_score(new)
        
        # 更新数据源
        if new.source not in existing.source:
            existing.source = f"{existing.source}, {new.source}"
        
        # 更新相关度分数（取最高）
        existing.relevance_score = max(existing.relevance_score, new.relevance_score)
        
        # 如果新数据更完整，使用新数据填充缺失字段
        if new_score > existing_score:
            if not existing.credit_code and new.credit_code:
                existing.credit_code = new.credit_code
            if not existing.legal_person and new.legal_person:
                existing.legal_person = new.legal_person
            if not existing.registered_capital and new.registered_capital:
                existing.registered_capital = new.registered_capital
            if not existing.establishment_date and new.establishment_date:
                existing.establishment_date = new.establishment_date
            if not existing.status and new.status:
                existing.status = new.status
            if not existing.industry and new.industry:
                existing.industry = new.industry
            if not existing.source_url and new.source_url:
                existing.source_url = new.source_url
    
    def _calculate_completeness_score(self, company: CompanyInfo) -> int:
        """计算企业信息的完整度评分"""
        score = 0
        if company.credit_code:
            score += 20
        if company.legal_person:
            score += 15
        if company.registered_capital:
            score += 15
        if company.establishment_date:
            score += 15
        if company.status:
            score += 15
        if company.industry:
            score += 10
        if company.source_url:
            score += 10
        return score
    
    def _filter_by_relevance(
        self, companies: List[CompanyInfo], keyword: str, min_score: float = 30.0
    ) -> List[CompanyInfo]:
        """
        根据相关度过滤搜索结果
        
        过滤掉与搜索关键词不相关的企业，避免返回无效结果。
        
        Args:
            companies: 企业列表
            keyword: 搜索关键词
            min_score: 最低相关度分数（0-100），低于此分数的结果将被过滤
            
        Returns:
            过滤后的企业列表
        """
        filtered = []
        keyword_lower = keyword.lower().strip()
        
        for company in companies:
            # 使用已有的相关度评分
            score = company.relevance_score
            
            # 额外检查：企业名称必须包含关键词的至少部分字符
            name_lower = company.name.lower()
            keyword_chars = set(keyword_lower)
            name_chars = set(name_lower)
            
            # 计算字符匹配率
            if keyword_chars:
                char_match_ratio = len(keyword_chars & name_chars) / len(keyword_chars)
            else:
                char_match_ratio = 0
            
            # 检查是否相关：
            # 1. 相关度分数达标
            # 2. 或者字符匹配率超过50%（防止误判）
            # 3. 或者是官方API返回的结果且分数不太低
            is_relevant = (
                score >= min_score or  # 相关度分数达标
                char_match_ratio >= 0.5 or  # 至少50%的关键词字符匹配
                keyword_lower in name_lower or  # 名称包含关键词
                name_lower in keyword_lower  # 关键词包含名称
            )
            
            # 特殊处理：如果企业名称与搜索词完全无关（字符匹配率<30%），直接过滤
            if char_match_ratio < 0.3 and score < 20:
                logger.debug(
                    "filtering_irrelevant_company",
                    company=company.name,
                    keyword=keyword,
                    score=score,
                    char_match_ratio=char_match_ratio
                )
                continue
            
            if is_relevant:
                filtered.append(company)
            else:
                logger.debug(
                    "filtering_low_relevance",
                    company=company.name,
                    keyword=keyword,
                    score=score
                )
        
        if len(filtered) < len(companies):
            logger.info(
                "relevance_filter_applied",
                keyword=keyword,
                original_count=len(companies),
                filtered_count=len(filtered),
                removed_count=len(companies) - len(filtered)
            )
        
        return filtered
    
    def _sort_by_relevance(
        self, companies: List[CompanyInfo], keyword: str
    ) -> List[CompanyInfo]:
        """
        按相关度排序

        排序规则：
        1. 相关度评分（主要）
        2. 信息完整度（次要）
        3. 数据源可信度（参考）
        4. 企业名称真实性加分
        """
        # 企业名称特征（真实企业更可能包含这些）
        company_suffixes = ["有限公司", "有限责任公司", "股份有限公司", "集团"]

        def sort_key(company: CompanyInfo) -> tuple:
            # 相关度评分
            relevance = company.relevance_score
            # 信息完整度
            completeness = self._calculate_completeness_score(company)
            # 数据源优先级（数值越小优先级越高）
            source_priority = next(
                (s.priority for s in self.sources if s.name == company.source.split(',')[0]),
                100
            )
            # 企业名称真实性加分：有完整公司后缀的优先
            name_bonus = 5 if any(company.name.endswith(suf) for suf in company_suffixes) else 0

            return (-relevance, -completeness, source_priority, name_bonus)

        return sorted(companies, key=sort_key)
    
    async def get_source_status(self) -> List[Dict[str, Any]]:
        """获取所有数据源的状态"""
        return [
            {
                "name": source.name,
                "enabled": source.enabled,
                "available": source.is_available(),
                "priority": source.priority
            }
            for source in self.sources
        ]


# =============================================================================
# 全局搜索服务实例
# =============================================================================

_company_search_service: Optional[CompanySearchService] = None
_service_lock = asyncio.Lock()


async def get_company_search_service() -> CompanySearchService:
    """
    获取企业搜索服务单例
    
    Returns:
        CompanySearchService实例
    """
    global _company_search_service
    
    if _company_search_service is None:
        async with _service_lock:
            if _company_search_service is None:
                _company_search_service = CompanySearchService()
                await _company_search_service.initialize()
    
    return _company_search_service


async def search_companies(
    keyword: str,
    limit: int = 10,
    use_cache: bool = True
) -> Dict[str, Any]:
    """
    便捷函数：搜索企业
    
    Args:
        keyword: 搜索关键词
        limit: 返回结果数量限制
        use_cache: 是否使用缓存
        
    Returns:
        搜索结果字典
        
    Example:
        >>> result = await search_companies("字节跳动", limit=5)
        >>> print(result["companies"])
    """
    service = await get_company_search_service()
    return await service.search(keyword, limit, use_cache)
