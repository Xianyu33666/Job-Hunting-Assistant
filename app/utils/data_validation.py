"""
数据验证工具 - 简化版数据验证接口
提供便捷的数据验证功能
"""
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union

from app.config.data_sources import (
    get_source_config,
    get_source_trust_level,
    get_validation_rules,
    requires_cross_validation,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class DataValidator:
    """
    数据验证器 - 简化版
    
    验证规则配置示例:
    {
        "company_name": {
            "required": True,
            "min_length": 2,
            "max_length": 100,
            "sources": ["一级"]
        },
        "registered_capital": {
            "required": False,
            "pattern": r"(\d+([.\d]+)?)(万|亿)?元",
            "sources": ["一级"]
        }
    }
    """
    
    # 验证规则配置
    RULES = {
        "company_name": {
            "required": True,
            "min_length": 2,
            "max_length": 100,
            "sources": ["一级"],
            "description": "企业全称"
        },
        "legal_person": {
            "required": False,
            "min_length": 2,
            "max_length": 20,
            "sources": ["一级", "二级"],
            "description": "法定代表人"
        },
        "registered_capital": {
            "required": False,
            "pattern": r"^\d+(\.\d+)?[万亿]?元?$",
            "sources": ["一级"],
            "description": "注册资本"
        },
        "employee_count": {
            "required": False,
            "pattern": r"^\d+[\d+\-~约]*人?$",
            "sources": ["二级"],
            "note": "估算数据，仅供参考"
        },
        "salary_data": {
            "required": False,
            "sources": ["二级"],
            "sample_size_min": 10,
            "note": "基于用户提交数据"
        },
        "establishment_date": {
            "required": False,
            "pattern": r"^\d{4}[年/\-]\d{1,2}[月/\-]\d{1,2}[日]?$",
            "sources": ["一级"],
            "description": "成立日期"
        },
        "credit_code": {
            "required": False,
            "pattern": r"^[A-Z0-9]{18}$",
            "sources": ["一级"],
            "description": "统一社会信用代码"
        },
    }
    
    # 数据来源等级映射
    SOURCE_LEVELS = {
        "aic": "一级",
        "tianyancha": "一级",
        "qcc": "一级",
        "national_credit": "一级",
        "boss_zhipin": "二级",
        "lagou": "二级",
        "liepin": "二级",
        "51job": "二级",
        "zhilian": "二级",
        "kanzhun": "二级",
        "maimai": "二级",
        "tavily": "三级",
        "google": "三级",
        "baidu": "三级",
        "zhihu": "三级",
        "weibo": "三级",
    }
    
    @classmethod
    def validate_field(cls, field_name: str, value: Any, source: str) -> Dict:
        """
        验证单个字段
        
        Args:
            field_name: 字段名称
            value: 字段值
            source: 数据来源
            
        Returns:
            {
                "valid": bool,
                "confidence": float,  # 置信度 0-1
                "warnings": [str],    # 警告信息
                "errors": [str],      # 错误信息
                "level": str          # 数据来源等级
            }
        """
        result = {
            "valid": True,
            "confidence": 1.0,
            "warnings": [],
            "errors": [],
            "level": cls._get_source_level(source)
        }
        
        # 获取字段规则
        rules = cls.RULES.get(field_name, {})
        
        # 检查必填
        if rules.get("required") and (value is None or str(value).strip() == ""):
            result["valid"] = False
            result["errors"].append(f"{rules.get('description', field_name)}为必填项")
            result["confidence"] = 0.0
            return result
        
        # 如果值为空且非必填，直接返回
        if value is None or str(value).strip() == "":
            return result
        
        value_str = str(value).strip()
        
        # 检查长度
        if "min_length" in rules:
            if len(value_str) < rules["min_length"]:
                result["warnings"].append(
                    f"{rules.get('description', field_name)}长度过短"
                )
                result["confidence"] *= 0.8
        
        if "max_length" in rules:
            if len(value_str) > rules["max_length"]:
                result["warnings"].append(
                    f"{rules.get('description', field_name)}长度过长"
                )
                result["confidence"] *= 0.9
        
        # 检查正则
        if "pattern" in rules:
            if not re.match(rules["pattern"], value_str):
                result["warnings"].append(
                    f"{rules.get('description', field_name)}格式可能不正确"
                )
                result["confidence"] *= 0.8
        
        # 检查样本量
        if "sample_size_min" in rules and isinstance(value, dict):
            sample_count = value.get("sample_count", 0)
            if sample_count < rules["sample_size_min"]:
                result["warnings"].append(
                    f"样本量不足({sample_count} < {rules['sample_size_min']})"
                )
                result["confidence"] *= 0.7
                if rules.get("note"):
                    result["warnings"].append(rules["note"])
        
        # 根据来源等级调整置信度
        trust_level = get_source_trust_level(source)
        if trust_level < 0.6:
            result["confidence"] *= trust_level
            result["warnings"].append("数据来源可信度较低")
        
        result["valid"] = len(result["errors"]) == 0
        result["confidence"] = round(result["confidence"], 2)
        
        return result
    
    @classmethod
    def validate_company_data(cls, data: Dict[str, Any]) -> Dict:
        """
        验证完整的企业数据
        
        Args:
            data: 企业数据字典
            
        Returns:
            {
                "valid": bool,
                "overall_confidence": float,
                "field_results": {field: result},
                "warnings": [str],
                "errors": [str],
                "recommendations": [str]
            }
        """
        source = data.get("source", "unknown")
        field_results = {}
        all_warnings = []
        all_errors = []
        
        # 验证每个字段
        for field_name, value in data.items():
            if field_name in cls.RULES:
                result = cls.validate_field(field_name, value, source)
                field_results[field_name] = result
                all_warnings.extend(result["warnings"])
                all_errors.extend(result["errors"])
        
        # 计算整体置信度
        if field_results:
            avg_confidence = sum(
                r["confidence"] for r in field_results.values()
            ) / len(field_results)
        else:
            avg_confidence = 0.5
        
        # 生成建议
        recommendations = cls._generate_recommendations(
            data, field_results, avg_confidence
        )
        
        return {
            "valid": len(all_errors) == 0,
            "overall_confidence": round(avg_confidence, 2),
            "field_results": field_results,
            "warnings": list(dict.fromkeys(all_warnings)),
            "errors": list(dict.fromkeys(all_errors)),
            "recommendations": recommendations
        }
    
    @classmethod
    def validate_data_freshness(cls, data_time: Union[str, datetime], 
                                max_age_days: int = 90) -> Dict:
        """
        验证数据时效性
        
        Args:
            data_time: 数据时间
            max_age_days: 最大允许天数
            
        Returns:
            {
                "fresh": bool,
                "age_days": int,
                "warning": str
            }
        """
        try:
            if isinstance(data_time, str):
                data_time = datetime.fromisoformat(
                    data_time.replace('Z', '+00:00')
                )
            
            age = datetime.now() - data_time
            age_days = age.days
            
            result = {
                "fresh": age_days <= max_age_days,
                "age_days": age_days,
                "warning": None
            }
            
            if age_days > max_age_days * 2:
                result["warning"] = f"数据已过期({age_days}天)，建议更新"
            elif age_days > max_age_days:
                result["warning"] = f"数据可能已过时({age_days}天)"
            
            return result
            
        except Exception as e:
            logger.warning("freshness_check_failed", error=str(e))
            return {
                "fresh": False,
                "age_days": -1,
                "warning": "无法验证数据时效性"
            }
    
    @classmethod
    def _get_source_level(cls, source: str) -> str:
        """获取数据来源等级"""
        # 尝试匹配来源标识
        for key, level in cls.SOURCE_LEVELS.items():
            if key.lower() in source.lower():
                return level
        
        # 根据信任度判断
        trust = get_source_trust_level(source)
        if trust >= 0.9:
            return "一级"
        elif trust >= 0.7:
            return "二级"
        else:
            return "三级"
    
    @classmethod
    def _generate_recommendations(cls, data: Dict, 
                                   field_results: Dict, 
                                   confidence: float) -> List[str]:
        """生成验证建议"""
        recommendations = []
        source = data.get("source", "unknown")
        
        # 检查是否需要交叉验证
        if requires_cross_validation(source):
            recommendations.append("建议进行多源交叉验证以提高可信度")
        
        # 低置信度建议
        if confidence < 0.6:
            recommendations.append("数据可信度较低，建议谨慎使用")
        
        # 检查关键字段
        key_fields = ["company_name", "legal_person", "registered_capital"]
        missing_key = [
            f for f in key_fields 
            if f not in data or not data.get(f)
        ]
        if missing_key:
            recommendations.append(
                f"建议补充以下信息: {', '.join(missing_key)}"
            )
        
        # 时效性建议
        if "update_time" in data:
            freshness = cls.validate_data_freshness(data["update_time"])
            if not freshness["fresh"]:
                recommendations.append("数据时效性不足，建议更新")
        
        return recommendations


# 便捷函数
def validate_company_field(field_name: str, value: Any, source: str) -> Dict:
    """验证企业数据单个字段的便捷函数"""
    return DataValidator.validate_field(field_name, value, source)


def validate_company(data: Dict[str, Any]) -> Dict:
    """验证企业数据的便捷函数"""
    return DataValidator.validate_company_data(data)


def check_data_freshness(data_time: Union[str, datetime], 
                         max_age_days: int = 90) -> Dict:
    """检查数据时效性的便捷函数"""
    return DataValidator.validate_data_freshness(data_time, max_age_days)
