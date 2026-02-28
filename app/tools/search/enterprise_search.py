"""
企业信息搜索工具 - 从权威企业数据源获取信息
数据来源：爱企查、企查查、天眼查、百度百科等
使用多源搜索聚合器整合多个搜索引擎结果
增强功能：企业名称规范化、智能合并、别名管理
"""
import httpx
import asyncio
from typing import Any, Dict, List, Optional, Set, Tuple
from app.core.logging import get_logger
from app.core.config import settings
from app.tools.search.aggregator import search_aggregator
from app.services.company_name_normalizer import (
    company_name_normalizer,
    NormalizedCompany,
    CHINA_REGIONS,
    COMPANY_TYPE_SUFFIXES,
)

logger = get_logger(__name__)


class EnterpriseSearchTool:
    """
    企业信息搜索工具
    使用多源搜索聚合器从多个权威数据源获取企业信息
    """
    
    def __init__(self):
        self.tavily_api_key = settings.TAVILY_API_KEY
        self.enabled = bool(self.tavily_api_key)
    
    async def search_companies(
        self, 
        company_name: str, 
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        搜索企业信息，返回精确匹配的企业列表
        
        搜索策略：
        1. 使用多源聚合器同时查询多个搜索引擎
        2. 从爱企查、企查查、天眼查、百度百科整合结果
        3. 智能去重和排序，返回最精确的企业信息
        """
        if not self.enabled:
            logger.warning("Enterprise search not enabled - no API key")
            return []
        
        logger.info("enterprise_search_start", company=company_name)
        
        # 使用多源搜索聚合器获取原始搜索结果
        raw_results = await search_aggregator.search_enterprise(
            company_name,
            max_results=max_results * 3,  # 获取更多结果用于筛选
            timeout=30.0
        )
        
        if not raw_results:
            logger.warning("no_raw_results", company=company_name)
            return []
        
        # 提取和标准化企业信息
        companies = []
        for result in raw_results:
            company_info = self._extract_company_info(result, company_name)
            if company_info:
                companies.append(company_info)
        
        # 去重并按相关性排序
        unique_companies = self._deduplicate_and_rank(companies, company_name)
        
        logger.info(
            "enterprise_search_completed",
            company=company_name,
            raw_results=len(raw_results),
            unique_companies=len(unique_companies)
        )
        
        return unique_companies[:max_results]
    
    def _extract_company_info(
        self, 
        result: Dict[str, Any], 
        query: str
    ) -> Optional[Dict[str, Any]]:
        """从多源搜索结果中提取企业信息"""
        title = result.get("title", "")
        url = result.get("url", "")
        content = result.get("content", "")
        
        # 识别主数据源（从URL）
        primary_source = "unknown"
        if "aiqicha.baidu.com" in url:
            primary_source = "爱企查"
        elif "qcc.com" in url:
            primary_source = "企查查"
        elif "tianyancha.com" in url:
            primary_source = "天眼查"
        elif "baike.baidu.com" in url:
            primary_source = "百度百科"
        elif "qixin.com" in url:
            primary_source = "启信宝"
        
        # 获取多源信息（如果有）
        sources = result.get("_sources", [])
        source_count = result.get("_source_count", 1)
        composite_score = result.get("_composite_score", 0)
        
        # 提取企业名称（优先从标题提取）
        company_name = self._extract_company_name_from_title(title)
        
        if not company_name:
            return None
        
        # 提取额外信息
        extra_info = self._extract_extra_info(content)
        
        # 清洗简介
        clean_snippet = self._clean_snippet(content)
        
        return {
            "name": company_name,
            "source": primary_source,
            "sources": sources,  # 多个搜索工具来源
            "source_count": source_count,  # 验证来源数量
            "url": url,
            "title": title,
            "snippet": clean_snippet,
            "score": result.get("_max_score", result.get("score", 0)),
            "relevance_score": composite_score,  # 多源聚合综合得分
            **extra_info
        }
    
    def _extract_company_name_from_title(self, title: str) -> Optional[str]:
        """从标题中提取企业名称，并进行完整性验证"""
        if not title:
            return None
        
        # 排除明显的非企业标题 - 知识产权、资质证书等非企业实体
        excluded_patterns = [
            "[PDF]", "PDF", "招股说明书", "年度报告", "招股意向书",
            "关于.*首次公开发行", "上市公告书", "审计报告", "法律意见书",
            "搜索结果", "百度搜索", "相关搜索", "广告",
            # 软件著作权、作品著作权
            "软件著作权", "作品著作权", "著作权查询", "著作权登记",
            # 商标
            "商标查询", "商标注册", "商标信息",
            # 专利
            "专利查询", "专利申请", "发明专利", "实用新型", "外观设计",
            # 资质证书
            "资质证书", "资质查询", "证书查询", "认证证书",
            # 其他知识产权
            "域名信息", "备案信息", "网站备案",
        ]
        
        for pattern in excluded_patterns:
            import re
            if re.search(pattern, title, re.IGNORECASE):
                logger.debug(f"排除非企业标题: {title} (匹配: {pattern})")
                return None
        
        # 移除常见的后缀（数据源标识）
        suffixes = [
            "_爱企查", "- 爱企查", "-爱企查",
            "- 企查查", "_企查查",
            "- 天眼查", "_天眼查",
            "- 百度百科", "_百度百科",
            "- 启信宝", "_启信宝",
            "公司简介", "企业信息", "工商信息",
            "- 搜索结果", "—",
        ]
        
        company_name = title
        for suffix in suffixes:
            if suffix in company_name:
                company_name = company_name.split(suffix)[0].strip()
        
        # 移除描述性后缀（如"怎么样"、"好不好"等）
        descriptive_suffixes = [
            "怎么样", "好不好", "靠谱吗", "值得去吗", 
            "评价", "如何", "简介", "介绍", "官网",
            "招聘", "薪资", "工资", "待遇", "福利",
            "面试", "笔试", "流程", "经验", 
            "地址", "电话", "联系方式",
            "是干什么的", "是什么公司", "公司怎么样",
            "怎么样_", "简介_", "招聘_",
        ]
        
        for suffix in descriptive_suffixes:
            if company_name.endswith(suffix):
                company_name = company_name[:-len(suffix)].strip()
        
        # 移除前缀数字和序号（如"1,"）
        company_name = re.sub(r'^[\d\s,\.]+', '', company_name).strip()
        
        # 清理其他常见后缀
        company_name = company_name.split("-")[0].split("|")[0].strip()
        
        # 验证是否是有效的企业名称
        if len(company_name) < 2 or len(company_name) > 100:
            return None
        
        # 验证是否包含中文字符（中国企业名称应包含中文）
        import re
        if not re.search(r'[\u4e00-\u9fff]', company_name):
            # 如果没有中文，可能是英文企业名，但至少应该包含字母
            if not re.search(r'[a-zA-Z]', company_name):
                return None
        
        # 验证企业名称完整性 - 允许更多企业类型后缀
        # 放宽限制：允许简称和部分后缀，避免过滤掉有效结果
        valid_suffixes = [
            # 完整后缀
            '有限公司', '有限责任公司', '股份有限公司', '股份公司',
            '集团有限公司', '集团公司', '实业有限公司', '实业公司',
            '科技有限公司', '科技公司', '信息技术有限公司', '网络有限公司',
            '发展有限公司', '开发公司', '控股公司', '投资管理公司',
            # 简化后缀
            '公司', '集团', '企业', '实业',
            # 英文企业类型
            'Inc', 'Corp', 'Ltd', 'Limited', 'LLC', 'Co.',
        ]
        
        # 检查是否包含有效的公司后缀
        has_valid_suffix = any(suffix in company_name for suffix in valid_suffixes)
        
        # 放宽检查：如果包含常见行业词汇，也接受（可能是简称）
        industry_keywords = ['科技', '技术', '网络', '信息', '电子', '软件', '互联网', 
                             '智能', '数字', '云', '大数据', '传媒', '文化', '教育',
                             '金融', '投资', '咨询', '服务', '贸易', '商贸', '物流']
        has_industry_keyword = any(kw in company_name for kw in industry_keywords)
        
        if not has_valid_suffix and not has_industry_keyword:
            logger.debug(f"企业名称不完整，缺少公司类型后缀: {company_name}")
            return None
        
        # 验证名称结构：至少应该包含 地名/字号 + 行业 + 组织形式
        # 简单的长度检查：完整企业名通常至少6个字符（如"深圳莫亚科技有限公司"）
        if len(company_name) < 6:
            logger.debug(f"企业名称过短，可能不完整: {company_name}")
            return None
        
        # 验证企业名称不以产品/系统/项目名称开头
        # 例如："莫亚科技综合业务系统_深圳市莫亚科技有限公司" 应该提取后面的企业名
        if '_' in company_name:
            # 处理带下划线的标题，提取企业名部分
            parts = company_name.split('_')
            for part in parts:
                part = part.strip()
                if any(suffix in part for suffix in valid_suffixes):
                    # 找到包含公司后缀的部分
                    company_name = part
                    break
        
        return company_name
    
    def _extract_extra_info(self, content: str) -> Dict[str, Any]:
        """从内容中提取额外企业信息"""
        info = {}
        
        # 提取统一社会信用代码
        import re
        credit_code_match = re.search(r'[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}', content)
        if credit_code_match:
            info["credit_code"] = credit_code_match.group(0)
        
        # 提取成立日期
        date_match = re.search(r'(\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{2}-\d{2}).{0,5}(成立|注册)', content)
        if date_match:
            info["establishment_date"] = date_match.group(1)
        
        # 提取法定代表人
        legal_match = re.search(r'法定代表人[：:]\s*([^\n,，。]+)', content)
        if legal_match:
            info["legal_person"] = legal_match.group(1).strip()
        
        # 提取注册资本
        capital_match = re.search(r'注册资本[：:]\s*([^\n,，。]+)', content)
        if capital_match:
            info["registered_capital"] = capital_match.group(1).strip()
        
        return info
    
    def _clean_snippet(self, content: str) -> str:
        """清洗企业简介，提取关键信息"""
        if not content:
            return ""
        
        import re
        
        # 移除HTML标签
        cleaned = re.sub(r'<[^>]+>', '', content)
        
        # 移除多余空格和换行
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # 提取基本信息段落
        # 匹配包含关键信息的句子
        key_patterns = [
            r'(基本情况[^。]*?[^。]*(?:该公司|主要经营|经营范围|$))',
            r'(成立于[^。]+)',
            r'(注册资本[^。]+)',
            r'(法定代表人[^。]+)',
            r'(位于[^。]+)',
            r'(该公司[^。]*(?:业务|主营|产品)[^。]*)',
        ]
        
        snippets = []
        for pattern in key_patterns:
            match = re.search(pattern, cleaned)
            if match:
                snippet = match.group(1).strip()
                if len(snippet) > 10:  # 确保不是太短
                    snippets.append(snippet)
        
        if snippets:
            # 去重并拼接
            seen = set()
            unique_snippets = []
            for s in snippets:
                if s not in seen:
                    seen.add(s)
                    unique_snippets.append(s)
            return ' '.join(unique_snippets[:3])  # 最多3条
        
        # 如果没有匹配到，返回前150个字符
        return cleaned[:150] + ("..." if len(cleaned) > 150 else "")
    
    def _deduplicate_and_rank(
        self, 
        companies: List[Dict[str, Any]], 
        query_name: str
    ) -> List[Dict[str, Any]]:
        """
        使用名称规范化服务进行智能去重、合并和排序
        
        改进：
        1. 使用规范化器聚类相似企业名称
        2. 为每个聚类选择最完整的名称作为主名称
        3. 保留所有别名供展示
        4. 提取总部信息
        """
        # 过滤无效结果
        valid_companies = []
        branch_companies = []
        
        for company in companies:
            name = company.get("name", "")
            title = company.get("title", "")
            
            if self._should_exclude_result(name, title):
                continue
            
            if self._is_branch_company(name):
                branch_companies.append(company)
            
            valid_companies.append(company)
        
        if not valid_companies:
            return []
        
        # 使用规范化服务进行聚类和合并
        normalized_results = company_name_normalizer.normalize_search_results(
            valid_companies,
            name_key="name",
            similarity_threshold=0.70  # 稍微降低阈值以合并更多变体
        )
        
        # 转换回字典格式并添加相关性评分
        unique_companies = []
        seen_core_names: Set[str] = set()
        
        for normalized in normalized_results:
            # 避免核心名称重复
            if normalized.core_name and normalized.core_name.lower() in seen_core_names:
                continue
            
            if normalized.core_name:
                seen_core_names.add(normalized.core_name.lower())
            
            # 从原始结果中获取额外信息
            extra_info = normalized.extra_info
            
            # 构建企业信息字典
            company_dict = {
                "name": normalized.canonical_name,  # 使用规范化后的完整名称
                "matched_name": normalized.matched_name,  # 原始匹配名称
                "aliases": normalized.aliases,  # 别名列表
                "completeness_score": normalized.completeness_score,
                "region": normalized.region,
                "company_type": normalized.company_type,
                "core_name": normalized.core_name,
                "source": extra_info.get("source", ""),
                "sources": extra_info.get("sources", []),
                "source_count": extra_info.get("source_count", 1),
                "url": extra_info.get("url", ""),
                "title": extra_info.get("title", ""),
                "snippet": extra_info.get("snippet", ""),
                "score": extra_info.get("score", 0),
                "credit_code": extra_info.get("credit_code"),
                "establishment_date": extra_info.get("establishment_date"),
                "legal_person": extra_info.get("legal_person"),
                "registered_capital": extra_info.get("registered_capital"),
            }
            
            # 计算相关性分数
            relevance_score = self._calculate_relevance_score(company_dict, query_name)
            
            # 根据名称完整度加分
            relevance_score += normalized.completeness_score * 0.2
            
            company_dict["relevance_score"] = relevance_score
            
            # 保留中等以上相关性的结果
            if relevance_score >= 35:
                unique_companies.append(company_dict)
            else:
                logger.debug(
                    f"低相关性结果被过滤: {normalized.canonical_name}, "
                    f"得分: {relevance_score:.2f}"
                )
        
        # 从分公司信息中提取并添加总部公司
        headquarters = self._extract_headquarters_from_branches(branch_companies, query_name)
        for hq in headquarters:
            # 检查总部是否已存在
            hq_core = company_name_normalizer.extract_name_components(hq["name"])[1]
            if hq_core and hq_core.lower() not in seen_core_names:
                unique_companies.append(hq)
                seen_core_names.add(hq_core.lower())
        
        # 按相关性分数排序
        unique_companies.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        logger.info(
            "deduplicate_and_rank_completed",
            input_count=len(companies),
            output_count=len(unique_companies),
            query=query_name
        )
        
        return unique_companies
    
    def _is_branch_company(self, name: str) -> bool:
        """检测是否为企业分公司"""
        branch_keywords = ["分公司", "支行", "分店", "分部", "分社", "分院", "分校"]
        return any(keyword in name for keyword in branch_keywords)
    
    def _extract_headquarters_from_branches(
        self, 
        branch_companies: List[Dict[str, Any]], 
        query_name: str
    ) -> List[Dict[str, Any]]:
        """从分公司信息中提取总部公司"""
        headquarters_list = []
        
        for branch in branch_companies:
            branch_name = branch.get("name", "")
            
            # 提取总部名称（移除分公司标识）
            # 例如："深圳市莫亚科技有限公司长沙分公司" -> "深圳市莫亚科技有限公司"
            import re
            
            # 移除分公司及前面的地名/编号
            # 匹配模式：公司名称 + (地名/编号) + (分公司/支行等)
            hq_name = re.sub(r'(.+?)(?:北京|上海|广州|深圳|天津|重庆|杭州|南京|武汉|成都|长沙|西安|苏州|郑州|大连|青岛|厦门|宁波|无锡|佛山|东莞|济南|哈尔滨|长春|沈阳|石家庄|太原|合肥|福州|南昌|昆明|贵阳|南宁|海口|兰州|银川|西宁|拉萨|乌鲁木齐|呼和浩特|\d+)*(?:分公司|支行|分店|分部|分社|分院|分校).*', r'\1', branch_name)
            
            # 清理可能残留的连接词，确保完整的公司后缀
            if '有限公司' not in hq_name and '公司' in hq_name:
                # 如果没有"有限公司"但有"公司"，尝试补全
                pass  # 保持原样即可
            
            # 确保名称合法
            if hq_name and len(hq_name) >= 4 and hq_name != branch_name:
                # 检查是否与查询词相关
                query_normalized = query_name.replace(" ", "").replace("有限公司", "").replace("公司", "")
                hq_normalized = hq_name.replace(" ", "").replace("有限公司", "").replace("公司", "")
                
                if query_normalized in hq_normalized or hq_normalized in query_normalized:
                    hq_company = {
                        "name": hq_name,
                        "source": f"{branch.get('source', 'unknown')} (从分公司推断)",
                        "sources": branch.get("sources", []),
                        "source_count": branch.get("source_count", 1),
                        "url": branch.get("url", ""),
                        "title": f"{hq_name} (总部)",
                        "snippet": f"总部公司（从{branch_name}推断）\n{branch.get('snippet', '')}"[:200],
                        "score": branch.get("score", 0) * 0.9,  # 总部得分略低于分公司
                        "relevance_score": branch.get("relevance_score", 0) * 0.9,
                        "is_inferred": True,  # 标记为推断结果
                        "branch_info": branch_name,
                        **{k: v for k, v in branch.items() if k not in [
                            "name", "source", "sources", "source_count", "url", 
                            "title", "snippet", "score", "relevance_score", "is_inferred", "branch_info"
                        ]}
                    }
                    headquarters_list.append(hq_company)
        
        return headquarters_list
    
    def _should_exclude_result(self, name: str, title: str) -> bool:
        """判断是否应该排除该结果"""
        if not name:
            return True
        
        # 排除PDF文档
        excluded_patterns = [
            "[PDF]", "(PDF)", "PDF文档", "pdf文件",
            "招股说明书", "年度报告", "招股意向书",
            "关于.*首次公开发行", "上市公告书",
            "审计报告", "法律意见书",
        ]
        
        combined_text = f"{name} {title}".lower()
        
        for pattern in excluded_patterns:
            if pattern.lower() in combined_text:
                return True
        
        return False
    
    def _calculate_relevance_score(
        self, 
        company: Dict[str, Any], 
        query_name: str
    ) -> float:
        """计算企业与查询名称的相关性分数 - 平衡精确与召回"""
        score = 0.0
        company_name = company.get("name", "").lower()
        query_lower = query_name.lower()
        
        # 提取核心关键词（去除"科技"、"有限公司"等通用词）
        def extract_core_keywords(name: str) -> set:
            """提取企业名称的核心关键词"""
            suffixes = ["有限公司", "有限责任公司", "股份公司", "股份有限公司", 
                       "科技", "技术", "信息", "网络", "软件", "咨询", "服务",
                       "集团", "控股", "实业", "贸易", "商贸", "电子", "智能",
                       "深圳", "北京", "上海", "广州", "杭州", "成都", "武汉",
                       "南京", "西安", "重庆", "天津", "苏州", "市"]
            core = name
            for suffix in suffixes:
                core = core.replace(suffix, "")
            return set([w for w in [core] if len(w) >= 2])
        
        query_core = extract_core_keywords(query_lower)
        company_core = extract_core_keywords(company_name)
        
        # 完全匹配得分最高
        if query_lower == company_name:
            score += 100
        # 查询词是企业名称的开头部分（如"腾讯"匹配"腾讯科技"）
        elif company_name.startswith(query_lower):
            score += 90
        # 企业名称包含完整查询词
        elif query_lower in company_name:
            if query_core and query_core.issubset(company_core):
                score += 85
            else:
                score += 75
        # 查询词包含企业名（用户输入的是全称）
        elif company_name in query_lower:
            score += 70
        # 核心关键词完全匹配
        elif query_core and query_core == company_core:
            score += 60
        # 核心关键词部分匹配（新增：提高召回率）
        elif query_core and company_core:
            overlap = len(query_core & company_core)
            if overlap > 0:
                overlap_ratio = overlap / max(len(query_core), 1)
                score += 40 * overlap_ratio
        # 字符级别的模糊匹配（新增：作为最后手段）
        else:
            query_chars = set(query_lower.replace(" ", ""))
            company_chars = set(company_name.replace(" ", ""))
            if query_chars and company_chars:
                char_overlap = len(query_chars & company_chars)
                char_ratio = char_overlap / max(len(query_chars), 1)
                if char_ratio > 0.6:  # 至少60%的字符匹配
                    score += 25 * char_ratio
        
        # 数据源权重
        source_weights = {
            "爱企查": 10,
            "企查查": 10,
            "天眼查": 9,
            "百度百科": 8,
            "启信宝": 8,
            "qianfan_baidu": 7,
            "tavily": 6,
            "serper": 5,
            "duckduckgo": 4,
        }
        source = company.get("source", "")
        for src_key, weight in source_weights.items():
            if src_key in source.lower():
                score += weight
                break
        else:
            score += 3  # 默认权重
        
        # Tavily 原始分数
        score += company.get("score", 0) * 8
        
        # 有额外工商信息加分
        if company.get("credit_code"):
            score += 5
        if company.get("establishment_date"):
            score += 3
        if company.get("legal_person"):
            score += 3
        if company.get("registered_capital"):
            score += 2
        
        return score


# 全局实例
enterprise_search_tool = EnterpriseSearchTool()
