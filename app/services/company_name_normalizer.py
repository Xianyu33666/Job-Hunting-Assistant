"""
企业名称规范化服务

功能：
1. 从搜索结果中提取完整企业名称（优先带地区前缀的全称）
2. 计算名称完整度评分
3. 聚类同一企业的不同名称变体（简称、曾用名、品牌名）
4. 返回规范化后的企业信息，保留所有别名
"""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Set, Tuple, Any

from app.core.logging import get_logger

logger = get_logger(__name__)


# 中国省级行政区和主要城市
CHINA_REGIONS = [
    # 直辖市
    "北京", "上海", "天津", "重庆",
    # 省份
    "河北", "山西", "辽宁", "吉林", "黑龙江", "江苏", "浙江", "安徽",
    "福建", "江西", "山东", "河南", "湖北", "湖南", "广东", "海南",
    "四川", "贵州", "云南", "陕西", "甘肃", "青海", "台湾",
    # 自治区
    "内蒙古", "广西", "西藏", "宁夏", "新疆",
    # 特别行政区
    "香港", "澳门",
    # 主要城市
    "深圳", "广州", "杭州", "南京", "苏州", "无锡", "宁波", "厦门",
    "青岛", "大连", "沈阳", "哈尔滨", "长春", "济南", "郑州", "武汉",
    "长沙", "成都", "西安", "昆明", "贵阳", "南宁", "福州", "合肥",
    "南昌", "太原", "石家庄", "呼和浩特", "兰州", "银川", "西宁",
    "乌鲁木齐", "拉萨", "海口", "珠海", "佛山", "东莞", "中山",
    "惠州", "江门", "汕头", "湛江", "茂名", "肇庆", "清远", "韶关",
    "揭阳", "汕尾", "潮州", "梅州", "河源", "云浮", "阳江",
]

# 公司类型后缀（按完整度排序）
COMPANY_TYPE_SUFFIXES = [
    "股份有限公司", "有限责任公司", "有限公司", "股份公司",
    "集团有限公司", "集团股份有限公司", "集团公司", "集团",
    "合伙企业", "个人独资企业", "企业",
    "Inc.", "Corp.", "Corporation", "Ltd.", "Limited", "LLC", "Co., Ltd.",
    "Co.,Ltd.", "Co. Ltd.", "Company", "公司",
]

# 行业关键词
INDUSTRY_KEYWORDS = [
    "科技", "技术", "网络", "信息", "电子", "软件", "互联网",
    "智能", "数字", "云", "传媒", "文化", "教育", "金融",
    "投资", "咨询", "服务", "贸易", "物流", "医疗", "生物",
    "新能源", "环保", "建筑", "房地产", "农业", "食品",
    "制造", "机械", "材料", "化工", "纺织", "电力",
]


@dataclass
class NormalizedCompany:
    """规范化后的企业信息"""
    canonical_name: str  # 规范化后的完整名称（最完整的版本）
    matched_name: str  # 原始搜索匹配到的名称
    aliases: List[str] = field(default_factory=list)  # 别名列表
    completeness_score: float = 0.0  # 名称完整度评分 0-100
    region: Optional[str] = None  # 识别出的地区
    company_type: Optional[str] = None  # 公司类型
    core_name: Optional[str] = None  # 核心名称（去掉地区和类型后缀）
    extra_info: Dict[str, Any] = field(default_factory=dict)  # 其他附加信息


class CompanyNameNormalizer:
    """企业名称规范化器"""

    def __init__(self):
        self.region_pattern = self._build_region_pattern()
        self.suffix_pattern = self._build_suffix_pattern()

    def _build_region_pattern(self) -> re.Pattern:
        """构建地区匹配正则"""
        regions_sorted = sorted(CHINA_REGIONS, key=len, reverse=True)
        pattern = r'^(' + '|'.join(re.escape(r) for r in regions_sorted) + r')(市|省|自治区|特别行政区)?'
        return re.compile(pattern)

    def _build_suffix_pattern(self) -> re.Pattern:
        """构建公司类型后缀匹配正则"""
        suffixes_sorted = sorted(COMPANY_TYPE_SUFFIXES, key=len, reverse=True)
        pattern = r'(' + '|'.join(re.escape(s) for s in suffixes_sorted) + r')$'
        return re.compile(pattern)

    def extract_name_components(self, name: str) -> Tuple[Optional[str], str, Optional[str]]:
        """
        提取企业名称的各组成部分

        Args:
            name: 企业名称

        Returns:
            (地区, 核心名称, 公司类型)
        """
        if not name:
            return None, "", None

        name = name.strip()
        region = None
        company_type = None

        # 提取地区
        region_match = self.region_pattern.match(name)
        if region_match:
            region = region_match.group(0)
            name = name[len(region):]

        # 提取公司类型后缀
        suffix_match = self.suffix_pattern.search(name)
        if suffix_match:
            company_type = suffix_match.group(1)
            name = name[:suffix_match.start()]

        core_name = name.strip()
        return region, core_name, company_type

    def calculate_completeness_score(self, name: str) -> float:
        """
        计算名称完整度评分

        评分标准：
        - 有地区前缀: +30分
        - 有公司类型后缀: +30分
        - 核心名称长度合理(2-20字): +20分
        - 包含行业关键词: +10分
        - 名称总长度合理(4-50字): +10分

        Returns:
            完整度评分 0-100
        """
        if not name:
            return 0.0

        score = 0.0
        region, core_name, company_type = self.extract_name_components(name)

        # 地区前缀
        if region:
            score += 30.0

        # 公司类型后缀
        if company_type:
            score += 30.0

        # 核心名称长度
        if 2 <= len(core_name) <= 20:
            score += 20.0

        # 行业关键词
        if any(kw in name for kw in INDUSTRY_KEYWORDS):
            score += 10.0

        # 总长度
        if 4 <= len(name) <= 50:
            score += 10.0

        return min(score, 100.0)

    def calculate_similarity(self, name1: str, name2: str) -> float:
        """
        计算两个企业名称的相似度

        使用多种策略：
        1. 完全匹配
        2. 核心名称匹配
        3. SequenceMatcher相似度

        Returns:
            相似度 0.0-1.0
        """
        if not name1 or not name2:
            return 0.0

        # 完全匹配
        if name1 == name2:
            return 1.0

        # 提取核心名称
        _, core1, _ = self.extract_name_components(name1)
        _, core2, _ = self.extract_name_components(name2)

        # 核心名称完全匹配
        if core1 and core2 and core1 == core2:
            return 0.95

        # 核心名称包含关系
        if core1 and core2:
            if core1 in core2 or core2 in core1:
                return 0.85

        # SequenceMatcher 相似度
        ratio = SequenceMatcher(None, name1, name2).ratio()

        # 核心名称相似度（权重更高）
        if core1 and core2:
            core_ratio = SequenceMatcher(None, core1, core2).ratio()
            return max(ratio, core_ratio * 0.9)

        return ratio

    def find_most_complete_name(self, names: List[str]) -> str:
        """
        从多个名称变体中找出最完整的名称

        Args:
            names: 名称列表

        Returns:
            最完整的名称
        """
        if not names:
            return ""

        if len(names) == 1:
            return names[0]

        scored_names = [(name, self.calculate_completeness_score(name)) for name in names]
        scored_names.sort(key=lambda x: (-x[1], -len(x[0])))
        return scored_names[0][0]

    def cluster_similar_names(
        self, 
        names: List[str], 
        similarity_threshold: float = 0.75
    ) -> List[List[str]]:
        """
        将相似的企业名称聚类

        Args:
            names: 名称列表
            similarity_threshold: 相似度阈值

        Returns:
            聚类结果，每个聚类是一个名称列表
        """
        if not names:
            return []

        clusters: List[List[str]] = []
        used: Set[int] = set()

        for i, name in enumerate(names):
            if i in used:
                continue

            cluster = [name]
            used.add(i)

            for j, other_name in enumerate(names):
                if j in used:
                    continue

                if self.calculate_similarity(name, other_name) >= similarity_threshold:
                    cluster.append(other_name)
                    used.add(j)

            clusters.append(cluster)

        return clusters

    def normalize_company(
        self,
        name: str,
        aliases: Optional[List[str]] = None,
        extra_info: Optional[Dict[str, Any]] = None
    ) -> NormalizedCompany:
        """
        规范化单个企业名称

        Args:
            name: 原始企业名称
            aliases: 已知的别名列表
            extra_info: 额外信息

        Returns:
            规范化后的企业信息
        """
        all_names = [name]
        if aliases:
            all_names.extend(aliases)

        # 去重
        all_names = list(set(all_names))

        # 找到最完整的名称
        canonical_name = self.find_most_complete_name(all_names)

        # 提取组成部分
        region, core_name, company_type = self.extract_name_components(canonical_name)

        # 计算完整度
        completeness_score = self.calculate_completeness_score(canonical_name)

        # 生成别名列表（排除规范名称）
        alias_list = [n for n in all_names if n != canonical_name]

        return NormalizedCompany(
            canonical_name=canonical_name,
            matched_name=name,
            aliases=alias_list,
            completeness_score=completeness_score,
            region=region,
            company_type=company_type,
            core_name=core_name,
            extra_info=extra_info or {}
        )

    def normalize_search_results(
        self,
        results: List[Dict[str, Any]],
        name_key: str = "name",
        similarity_threshold: float = 0.75
    ) -> List[NormalizedCompany]:
        """
        规范化搜索结果列表

        对搜索结果进行：
        1. 提取所有企业名称
        2. 聚类相似名称
        3. 为每个聚类选择最完整的名称作为规范名称
        4. 合并同一企业的信息

        Args:
            results: 搜索结果列表
            name_key: 名称字段的key
            similarity_threshold: 相似度阈值

        Returns:
            规范化后的企业列表
        """
        if not results:
            return []

        # 提取所有名称和对应的信息
        name_to_info: Dict[str, List[Dict[str, Any]]] = {}
        all_names: List[str] = []

        for result in results:
            name = result.get(name_key, "")
            if not name:
                continue

            name = name.strip()
            all_names.append(name)

            if name not in name_to_info:
                name_to_info[name] = []
            name_to_info[name].append(result)

        # 聚类相似名称
        clusters = self.cluster_similar_names(all_names, similarity_threshold)

        normalized_companies: List[NormalizedCompany] = []

        for cluster in clusters:
            # 找到最完整的名称
            canonical_name = self.find_most_complete_name(cluster)

            # 收集所有信息
            all_info: List[Dict[str, Any]] = []
            for name in cluster:
                all_info.extend(name_to_info.get(name, []))

            # 合并信息（取最完整的）
            merged_info = self._merge_company_info(all_info)

            # 创建规范化企业
            region, core_name, company_type = self.extract_name_components(canonical_name)
            completeness_score = self.calculate_completeness_score(canonical_name)

            aliases = [n for n in cluster if n != canonical_name]

            normalized = NormalizedCompany(
                canonical_name=canonical_name,
                matched_name=cluster[0] if cluster else "",
                aliases=aliases,
                completeness_score=completeness_score,
                region=region,
                company_type=company_type,
                core_name=core_name,
                extra_info=merged_info
            )

            normalized_companies.append(normalized)

        # 按完整度排序
        normalized_companies.sort(key=lambda x: -x.completeness_score)

        logger.info(
            "normalize_search_results_completed",
            input_count=len(results),
            output_count=len(normalized_companies),
            clusters_count=len(clusters)
        )

        return normalized_companies

    def _merge_company_info(self, info_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        合并多个企业信息，保留最完整的数据

        Args:
            info_list: 企业信息列表

        Returns:
            合并后的信息
        """
        if not info_list:
            return {}

        if len(info_list) == 1:
            return info_list[0]

        merged = {}
        fields_priority = [
            "credit_code", "legal_person", "registered_capital",
            "establishment_date", "status", "industry", "address",
            "source", "source_url", "relevance_score"
        ]

        for field in fields_priority:
            for info in info_list:
                value = info.get(field)
                if value and value not in [None, "", "未知", "N/A"]:
                    if field not in merged or not merged[field]:
                        merged[field] = value
                        break

        # 合并来源
        sources = set()
        for info in info_list:
            source = info.get("source", "")
            if source:
                sources.add(source)
        if sources:
            merged["sources"] = list(sources)
            if "source" not in merged:
                merged["source"] = ", ".join(sources)

        # 取最高相关度
        scores = [info.get("relevance_score", 0) for info in info_list]
        if scores:
            merged["relevance_score"] = max(scores)

        return merged

    def enhance_with_full_name(
        self,
        short_name: str,
        candidates: List[str]
    ) -> Optional[str]:
        """
        从候选列表中找到短名称对应的完整名称

        Args:
            short_name: 短名称/简称
            candidates: 候选完整名称列表

        Returns:
            找到的完整名称，或None
        """
        if not short_name or not candidates:
            return None

        # 提取短名称的核心
        _, short_core, _ = self.extract_name_components(short_name)
        if not short_core:
            return None

        best_match = None
        best_score = 0.0

        for candidate in candidates:
            _, candidate_core, _ = self.extract_name_components(candidate)

            # 核心名称匹配
            if candidate_core and short_core in candidate_core:
                score = self.calculate_completeness_score(candidate)
                if score > best_score:
                    best_score = score
                    best_match = candidate

        return best_match


# 全局实例
company_name_normalizer = CompanyNameNormalizer()
