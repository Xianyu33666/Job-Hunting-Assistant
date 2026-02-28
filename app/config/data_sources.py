"""
数据源可信度配置
定义各类数据源的信任等级和验证规则
"""
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Any


class DataSourceCategory(str, Enum):
    """数据源类别"""
    OFFICIAL_API = "official_api"           # 官方API
    RECRUITMENT_PLATFORM = "recruitment_platform"  # 招聘平台
    REVIEW_PLATFORM = "review_platform"     # 评价平台
    NEWS_MEDIA = "news_media"               # 新闻媒体
    SEARCH_ENGINE = "search_engine"         # 搜索引擎
    SOCIAL_MEDIA = "social_media"           # 社交媒体


@dataclass
class DataSourceConfig:
    """数据源配置"""
    name: str                               # 数据源名称
    name_cn: str                            # 中文名称
    category: DataSourceCategory            # 类别
    trust_level: float                      # 信任等级 0-1
    requires_cross_validation: bool         # 是否需要交叉验证
    update_frequency_days: int              # 建议更新频率（天）
    sample_size_min: int                    # 最小样本量要求
    description: str                        # 描述
    validation_rules: List[str]             # 适用的验证规则


# ==================== 数据源可信度配置 ====================

DATA_SOURCE_TRUST_LEVEL: Dict[str, Dict[str, Any]] = {
    DataSourceCategory.OFFICIAL_API: {
        "aic": {                            # 爱企查
            "name_cn": "爱企查",
            "trust_level": 0.95,
            "requires_cross_validation": False,
            "update_frequency_days": 7,
            "sample_size_min": 1,
            "description": "百度官方工商数据平台，数据权威可靠"
        },
        "tianyancha": {                     # 天眼查
            "name_cn": "天眼查",
            "trust_level": 0.95,
            "requires_cross_validation": False,
            "update_frequency_days": 7,
            "sample_size_min": 1,
            "description": "知名商业查询平台，工商数据准确"
        },
        "qcc": {                            # 企查查
            "name_cn": "企查查",
            "trust_level": 0.95,
            "requires_cross_validation": False,
            "update_frequency_days": 7,
            "sample_size_min": 1,
            "description": "企业信息查询平台，数据来源官方"
        },
        "national_credit": {                # 国家企业信用信息公示系统
            "name_cn": "国家企业信用信息公示系统",
            "trust_level": 0.98,
            "requires_cross_validation": False,
            "update_frequency_days": 1,
            "sample_size_min": 1,
            "description": "国家官方工商数据，最权威来源"
        },
    },
    DataSourceCategory.RECRUITMENT_PLATFORM: {
        "boss_zhipin": {                    # Boss直聘
            "name_cn": "Boss直聘",
            "trust_level": 0.85,
            "requires_cross_validation": True,
            "update_frequency_days": 14,
            "sample_size_min": 5,
            "description": "用户上传数据，需交叉验证"
        },
        "lagou": {                          # 拉勾
            "name_cn": "拉勾网",
            "trust_level": 0.85,
            "requires_cross_validation": True,
            "update_frequency_days": 14,
            "sample_size_min": 5,
            "description": "互联网行业招聘，数据较为准确"
        },
        "liepin": {                         # 猎聘
            "name_cn": "猎聘",
            "trust_level": 0.80,
            "requires_cross_validation": True,
            "update_frequency_days": 14,
            "sample_size_min": 5,
            "description": "中高端人才招聘，用户上传数据"
        },
        "51job": {                          # 前程无忧
            "name_cn": "前程无忧",
            "trust_level": 0.80,
            "requires_cross_validation": True,
            "update_frequency_days": 14,
            "sample_size_min": 5,
            "description": "综合性招聘平台，数据量较大"
        },
        "zhilian": {                        # 智联招聘
            "name_cn": "智联招聘",
            "trust_level": 0.80,
            "requires_cross_validation": True,
            "update_frequency_days": 14,
            "sample_size_min": 5,
            "description": "老牌招聘网站，覆盖面广"
        },
    },
    DataSourceCategory.REVIEW_PLATFORM: {
        "kanzhun": {                        # 看准网
            "name_cn": "看准网",
            "trust_level": 0.75,
            "requires_cross_validation": True,
            "update_frequency_days": 30,
            "sample_size_min": 10,
            "description": "员工匿名评价，需考虑样本偏差"
        },
        "maimai": {                         # 脉脉
            "name_cn": "脉脉",
            "trust_level": 0.70,
            "requires_cross_validation": True,
            "update_frequency_days": 30,
            "sample_size_min": 10,
            "description": "职场社交平台，评价较为主观"
        },
        "glassdoor_cn": {                   # Glassdoor中国
            "name_cn": "Glassdoor中国",
            "trust_level": 0.70,
            "requires_cross_validation": True,
            "update_frequency_days": 30,
            "sample_size_min": 5,
            "description": "国际职场评价网站"
        },
    },
    DataSourceCategory.NEWS_MEDIA: {
        "official_news": {                  # 官方媒体
            "name_cn": "官方媒体",
            "trust_level": 0.80,
            "requires_cross_validation": False,
            "update_frequency_days": 1,
            "sample_size_min": 1,
            "description": "新华网、人民网等官方媒体"
        },
        "major_portals": {                  # 大型门户网站
            "name_cn": "大型门户网站",
            "trust_level": 0.75,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 1,
            "description": "新浪、网易、腾讯等门户"
        },
        "tech_media": {                     # 科技媒体
            "name_cn": "科技媒体",
            "trust_level": 0.70,
            "requires_cross_validation": True,
            "update_frequency_days": 3,
            "sample_size_min": 1,
            "description": "36氪、虎嗅、IT之家等"
        },
        "finance_media": {                  # 财经媒体
            "name_cn": "财经媒体",
            "trust_level": 0.75,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 1,
            "description": "财新、第一财经、证券时报等"
        },
        "self_media": {                     # 自媒体
            "name_cn": "自媒体",
            "trust_level": 0.40,
            "requires_cross_validation": True,
            "update_frequency_days": 7,
            "sample_size_min": 3,
            "description": "个人公众号、博客等，需谨慎对待"
        },
    },
    DataSourceCategory.SEARCH_ENGINE: {
        "tavily": {                         # Tavily AI搜索
            "name_cn": "Tavily",
            "trust_level": 0.60,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 3,
            "description": "AI搜索聚合，需人工核实"
        },
        "google": {                         # Google搜索
            "name_cn": "Google",
            "trust_level": 0.60,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 3,
            "description": "通用搜索引擎"
        },
        "baidu": {                          # 百度搜索
            "name_cn": "百度",
            "trust_level": 0.50,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 3,
            "description": "国内主流搜索引擎"
        },
        "bing": {                           # Bing搜索
            "name_cn": "必应",
            "trust_level": 0.55,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 3,
            "description": "微软搜索引擎"
        },
    },
    DataSourceCategory.SOCIAL_MEDIA: {
        "zhihu": {                          # 知乎
            "name_cn": "知乎",
            "trust_level": 0.65,
            "requires_cross_validation": True,
            "update_frequency_days": 7,
            "sample_size_min": 5,
            "description": "问答社区，内容质量参差不齐"
        },
        "weibo": {                          # 微博
            "name_cn": "微博",
            "trust_level": 0.55,
            "requires_cross_validation": True,
            "update_frequency_days": 1,
            "sample_size_min": 10,
            "description": "社交媒体，信息传播快但需核实"
        },
        "xiaohongshu": {                    # 小红书
            "name_cn": "小红书",
            "trust_level": 0.50,
            "requires_cross_validation": True,
            "update_frequency_days": 7,
            "sample_size_min": 5,
            "description": "生活方式分享平台"
        },
        "douyin": {                         # 抖音
            "name_cn": "抖音",
            "trust_level": 0.45,
            "requires_cross_validation": True,
            "update_frequency_days": 7,
            "sample_size_min": 5,
            "description": "短视频平台，信息碎片化"
        },
    },
}


# ==================== 信任等级阈值配置 ====================

TRUST_LEVEL_THRESHOLDS = {
    "high": 0.80,           # 高信任度：无需额外验证
    "medium": 0.60,         # 中等信任度：建议交叉验证
    "low": 0.40,            # 低信任度：必须交叉验证
    "untrusted": 0.00,      # 不可信：需要人工审核
}


# ==================== 数据验证规则配置 ====================

VALIDATION_RULES = {
    "company_basic": {
        "required_fields": ["name", "source", "collection_time"],
        "optional_fields": ["website", "industry", "company_type", "employee_count", 
                           "establishment_date", "registered_capital", "legal_representative"],
        "max_age_days": 90,
        "min_trust_level": 0.60,
    },
    "company_reviews": {
        "required_fields": ["source", "sample_count", "collection_time"],
        "optional_fields": ["average_rating", "pros_summary", "cons_summary", "rating_distribution"],
        "max_age_days": 180,
        "min_sample_size": 10,
        "min_trust_level": 0.50,
    },
    "salary_data": {
        "required_fields": ["position", "salary_range", "sample_count", "source"],
        "optional_fields": ["department", "salary_min", "salary_max", "education_requirement", "experience_requirement"],
        "max_age_days": 90,
        "min_sample_size": 5,
        "min_trust_level": 0.60,
    },
    "risk_info": {
        "required_fields": ["type", "severity", "title", "source"],
        "optional_fields": ["description", "source_url", "occurred_at", "is_resolved"],
        "max_age_days": 365,
        "min_trust_level": 0.50,
    },
    "news_info": {
        "required_fields": ["title", "source", "date"],
        "optional_fields": ["summary", "url", "sentiment"],
        "max_age_days": 30,
        "min_trust_level": 0.40,
    },
    "job_info": {
        "required_fields": ["title", "company", "source", "publish_time"],
        "optional_fields": ["salary_range", "location", "requirements", "description"],
        "max_age_days": 30,
        "min_trust_level": 0.60,
    },
}


# ==================== 异常检测阈值配置 ====================

ANOMALY_THRESHOLDS = {
    "employee_count": {
        "max_reasonable": 2_000_000,    # 最大合理员工数（沃尔玛约200万）
        "min_reasonable": 1,             # 最小合理员工数
    },
    "registered_capital": {
        "max_reasonable": 100_000_000_000,  # 最大合理注册资本（1000亿）
        "min_reasonable": 0,
    },
    "salary_range": {
        "max_monthly_salary": 500_000,   # 最大合理月薪（50万）
        "min_monthly_salary": 1_000,     # 最小合理月薪（1000元）
    },
    "company_age": {
        "max_years": 200,                # 最大合理企业年龄
        "min_establishment_year": 1900,  # 最早合理成立年份
    },
    "review_rating": {
        "min": 1.0,
        "max": 5.0,
        "suspicious_extreme_threshold": 0.1,  # 极端评价占比阈值
    },
}


# ==================== 辅助函数 ====================

def get_source_trust_level(source: str) -> float:
    """
    获取数据源信任等级
    
    Args:
        source: 数据源标识
        
    Returns:
        信任等级 0-1，未找到返回0.5
    """
    for category, sources in DATA_SOURCE_TRUST_LEVEL.items():
        if source in sources:
            return sources[source]["trust_level"]
    return 0.5


def get_source_config(source: str) -> Optional[Dict[str, Any]]:
    """
    获取数据源完整配置
    
    Args:
        source: 数据源标识
        
    Returns:
        数据源配置字典，未找到返回None
    """
    for category, sources in DATA_SOURCE_TRUST_LEVEL.items():
        if source in sources:
            config = sources[source].copy()
            config["id"] = source
            config["category"] = category
            return config
    return None


def requires_cross_validation(source: str) -> bool:
    """
    判断数据源是否需要交叉验证
    
    Args:
        source: 数据源标识
        
    Returns:
        是否需要交叉验证
    """
    config = get_source_config(source)
    if config:
        return config.get("requires_cross_validation", True)
    return True


def get_validation_rules(data_type: str) -> Dict[str, Any]:
    """
    获取指定数据类型的验证规则
    
    Args:
        data_type: 数据类型标识
        
    Returns:
        验证规则配置
    """
    return VALIDATION_RULES.get(data_type, {})


def calculate_combined_trust_level(sources: List[str]) -> float:
    """
    计算多个数据源的综合信任等级
    
    Args:
        sources: 数据源标识列表
        
    Returns:
        综合信任等级
    """
    if not sources:
        return 0.0
    
    trust_levels = [get_source_trust_level(s) for s in sources]
    # 使用加权平均，高信任度数据源权重更大
    weights = [t ** 2 for t in trust_levels]
    total_weight = sum(weights)
    
    if total_weight == 0:
        return 0.0
    
    return sum(t * w for t, w in zip(trust_levels, weights)) / total_weight
