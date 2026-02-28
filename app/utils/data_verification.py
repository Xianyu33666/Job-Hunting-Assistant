"""
数据真实性验证工具
提供数据验证、交叉验证、置信度评估等功能

版本: 1.0.0
更新日期: 2026-02-26
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import json
import re

from app.core.logging import get_logger

logger = get_logger(__name__)


class VerificationStatus(str, Enum):
    """验证状态"""
    VERIFIED = "verified"           # 已验证
    UNVERIFIED = "unverified"       # 未验证
    DISPUTED = "disputed"           # 存在争议
    INSUFFICIENT_DATA = "insufficient_data"  # 数据不足
    OUTDATED = "outdated"           # 已过期
    FABRICATION_SUSPECTED = "fabrication_suspected"  # 疑似编造


class ConfidenceLevel(str, Enum):
    """置信度等级"""
    HIGH = "high"           # 0.85-1.0
    MEDIUM = "medium"       # 0.60-0.84
    LOW = "low"             # 0.40-0.59
    VERY_LOW = "very_low"   # 0.20-0.39
    UNVERIFIED = "unverified"  # < 0.20


@dataclass
class DataSource:
    """数据来源信息"""
    name: str                           # 来源名称
    url: Optional[str] = None           # 来源链接
    trust_score: float = 0.5            # 信任度评分 0-1
    data_date: Optional[str] = None     # 数据日期
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "url": self.url,
            "trust_score": round(self.trust_score, 4),
            "data_date": self.data_date
        }


@dataclass
class VerifiedField:
    """已验证的字段"""
    field_name: str
    value: Any
    sources: List[DataSource]
    confidence: float
    status: VerificationStatus
    verified_at: datetime = field(default_factory=datetime.now)
    notes: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "field_name": self.field_name,
            "value": self.value,
            "sources": [s.to_dict() for s in self.sources],
            "confidence": round(self.confidence, 4),
            "confidence_level": self.get_confidence_level(),
            "status": self.status.value,
            "verified_at": self.verified_at.isoformat(),
            "notes": self.notes
        }
    
    def get_confidence_level(self) -> str:
        """获取置信度等级"""
        if self.confidence >= 0.85:
            return ConfidenceLevel.HIGH.value
        elif self.confidence >= 0.60:
            return ConfidenceLevel.MEDIUM.value
        elif self.confidence >= 0.40:
            return ConfidenceLevel.LOW.value
        elif self.confidence >= 0.20:
            return ConfidenceLevel.VERY_LOW.value
        else:
            return ConfidenceLevel.UNVERIFIED.value


@dataclass
class CrossValidationItem:
    """交叉验证项"""
    field_name: str
    values_by_source: Dict[str, Any]    # 各来源的值
    is_consistent: bool
    agreement_score: float              # 一致性得分 0-1
    discrepancies: List[Dict[str, Any]]
    recommendation: str


@dataclass
class VerificationResult:
    """验证结果"""
    data_type: str                      # 数据类型
    overall_confidence: float           # 整体置信度
    status: VerificationStatus
    verified_fields: List[VerifiedField]
    missing_fields: List[str]
    conflicting_fields: List[CrossValidationItem]
    warnings: List[str]
    recommendations: List[str]
    verified_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "data_type": self.data_type,
            "overall_confidence": round(self.overall_confidence, 4),
            "status": self.status.value,
            "verified_fields": [f.to_dict() for f in self.verified_fields],
            "missing_fields": self.missing_fields,
            "conflicting_fields": [
                {
                    "field_name": c.field_name,
                    "values_by_source": c.values_by_source,
                    "is_consistent": c.is_consistent,
                    "agreement_score": round(c.agreement_score, 4),
                    "discrepancies": c.discrepancies,
                    "recommendation": c.recommendation
                }
                for c in self.conflicting_fields
            ],
            "warnings": self.warnings,
            "recommendations": self.recommendations,
            "verified_at": self.verified_at.isoformat()
        }


class DataVerification:
    """数据真实性验证器"""
    
    # 数据源信任度评分
    SOURCE_TRUST_SCORES = {
        # 官方来源（最高信任度）
        "国家企业信用信息公示系统": 0.99,
        "工商登记": 0.98,
        "企业官网": 0.95,
        
        # 权威企业信息平台
        "天眼查": 0.90,
        "爱企查": 0.90,
        "企查查": 0.88,
        
        # 权威招聘平台
        "Boss直聘": 0.80,
        "拉勾": 0.78,
        "猎聘": 0.78,
        "智联招聘": 0.75,
        "前程无忧": 0.75,
        
        # 员工评价平台
        "看准网": 0.75,
        "脉脉": 0.70,
        
        # 新闻来源
        "新华社": 0.95,
        "人民日报": 0.95,
        "36氪": 0.80,
        "虎嗅": 0.75,
        "界面新闻": 0.80,
        "财经网": 0.82,
        
        # 法律文书
        "裁判文书网": 0.95,
        "执行信息公开网": 0.95,
        
        # 社交媒体（较低信任度）
        "知乎": 0.50,
        "微博": 0.45,
        "小红书": 0.40,
        "豆瓣": 0.40,
    }
    
    # 异常阈值
    ANOMALY_THRESHOLDS = {
        "registered_capital_max": 1_000_000_000_000,  # 1万亿（异常高）
        "registered_capital_min": 10_000,              # 1万（异常低）
        "employee_count_max": 5_000_000,              # 500万（异常高）
        "salary_monthly_max": 1_000_000,              # 100万/月（异常高）
        "salary_monthly_min": 1_000,                  # 1000/月（异常低）
        "data_age_days_max": 730,                     # 2年（过期）
    }
    
    def __init__(self):
        self.logger = logger
    
    def verify_company_info(self, info: Dict[str, Any]) -> VerificationResult:
        """
        验证企业信息的真实性
        
        Args:
            info: 企业信息字典
            
        Returns:
            验证结果
        """
        verified_fields = []
        missing_fields = []
        warnings = []
        recommendations = []
        
        # 关键字段检查
        key_fields = [
            ("company_name", "企业名称"),
            ("legal_representative", "法定代表人"),
            ("registered_capital", "注册资本"),
            ("establishment_date", "成立日期"),
            ("credit_code", "统一社会信用代码"),
        ]
        
        for field_key, field_name in key_fields:
            field_data = self._extract_field_data(info, field_key)
            
            if field_data is None or field_data.get("value") is None:
                missing_fields.append(field_key)
                warnings.append(f"缺少{field_name}")
                continue
            
            # 验证字段
            verified_field = self._verify_field(field_key, field_data)
            verified_fields.append(verified_field)
            
            # 检查异常值
            anomaly = self._check_anomaly(field_key, field_data.get("value"))
            if anomaly:
                warnings.append(f"{field_name}可能存在异常: {anomaly}")
        
        # 检查数据来源多样性
        source_count = len(set(f.sources[0].name for f in verified_fields if f.sources))
        if source_count < 2:
            recommendations.append("建议增加数据来源以提高可信度")
        
        # 计算整体置信度
        if verified_fields:
            overall_confidence = sum(f.confidence for f in verified_fields) / len(verified_fields)
        else:
            overall_confidence = 0.0
        
        # 确定验证状态
        if any(w for w in warnings if "异常" in w):
            status = VerificationStatus.FABRICATION_SUSPECTED
        elif missing_fields:
            status = VerificationStatus.INSUFFICIENT_DATA
        else:
            status = VerificationStatus.VERIFIED
        
        return VerificationResult(
            data_type="company_info",
            overall_confidence=overall_confidence,
            status=status,
            verified_fields=verified_fields,
            missing_fields=missing_fields,
            conflicting_fields=[],
            warnings=warnings,
            recommendations=recommendations
        )
    
    def cross_verify(self, sources: List[Dict[str, Any]], field_mapping: Optional[Dict[str, List[str]]] = None) -> Dict[str, Any]:
        """
        多源交叉验证
        
        Args:
            sources: 各来源的数据字典列表
            field_mapping: 字段映射（不同来源的同义字段）
            
        Returns:
            交叉验证结果
        """
        if len(sources) < 2:
            return {
                "can_verify": False,
                "message": "需要至少2个数据源进行交叉验证",
                "results": []
            }
        
        # 默认字段映射
        if field_mapping is None:
            field_mapping = {
                "company_name": ["name", "company_name", "enterprise_name", "企业名称"],
                "legal_representative": ["legal_person", "legal_representative", "法定代表人", "法人"],
                "registered_capital": ["registered_capital", "reg_capital", "注册资本"],
                "establishment_date": ["establishment_date", "setup_date", "成立日期"],
                "credit_code": ["credit_code", "unified_code", "统一社会信用代码"],
            }
        
        results = []
        
        for standard_field, possible_names in field_mapping.items():
            values_by_source = {}
            
            for i, source in enumerate(sources):
                source_name = source.get("_source", f"source_{i}")
                
                # 尝试找到字段值
                value = None
                for name in possible_names:
                    if name in source:
                        value = source[name]
                        break
                
                if value is not None:
                    values_by_source[source_name] = value
            
            if len(values_by_source) >= 2:
                # 进行一致性检查
                agreement_score, is_consistent, discrepancies = self._calculate_agreement(
                    values_by_source, standard_field
                )
                
                recommendation = "数据一致" if is_consistent else "建议核实数据差异"
                
                results.append(CrossValidationItem(
                    field_name=standard_field,
                    values_by_source=values_by_source,
                    is_consistent=is_consistent,
                    agreement_score=agreement_score,
                    discrepancies=discrepancies,
                    recommendation=recommendation
                ))
        
        # 计算整体一致性
        if results:
            overall_agreement = sum(r.agreement_score for r in results) / len(results)
        else:
            overall_agreement = 0.0
        
        return {
            "can_verify": True,
            "overall_agreement_score": round(overall_agreement, 4),
            "consistent_fields_count": sum(1 for r in results if r.is_consistent),
            "conflicting_fields_count": sum(1 for r in results if not r.is_consistent),
            "results": [
                {
                    "field_name": r.field_name,
                    "values_by_source": r.values_by_source,
                    "is_consistent": r.is_consistent,
                    "agreement_score": round(r.agreement_score, 4),
                    "discrepancies": r.discrepancies,
                    "recommendation": r.recommendation
                }
                for r in results
            ]
        }
    
    def verify_review_data(self, reviews: List[Dict[str, Any]]) -> VerificationResult:
        """
        验证评价数据的真实性
        
        Args:
            reviews: 评价数据列表
            
        Returns:
            验证结果
        """
        verified_fields = []
        warnings = []
        recommendations = []
        
        # 检查样本量
        sample_count = len(reviews)
        if sample_count < 5:
            warnings.append(f"评价样本量严重不足（仅{sample_count}条）")
            confidence = 0.2
        elif sample_count < 20:
            warnings.append(f"评价样本量有限（{sample_count}条）")
            confidence = 0.5
        else:
            confidence = 0.7
        
        # 检查来源多样性
        sources = set()
        for review in reviews:
            source = review.get("source") or review.get("platform")
            if source:
                sources.add(source)
        
        if len(sources) < 2:
            warnings.append("评价数据来源单一，可能存在偏差")
            confidence *= 0.8
        
        # 检查时间分布
        dates = []
        for review in reviews:
            date = review.get("date") or review.get("review_date")
            if date:
                dates.append(date)
        
        # 检查是否有集中发布的可疑情况
        if dates:
            from collections import Counter
            date_counts = Counter(dates)
            max_count = max(date_counts.values())
            if max_count > sample_count * 0.3:
                warnings.append(f"评价时间分布异常集中，可能存在刷评嫌疑")
                confidence *= 0.7
        
        # 检查评价内容质量
        suspicious_count = 0
        for review in reviews:
            content = review.get("content", "")
            # 检查模板化评价
            if len(content) < 10 or content in ["好", "不错", "可以"]:
                suspicious_count += 1
        
        if suspicious_count > sample_count * 0.2:
            warnings.append(f"发现{suspicious_count}条疑似模板化评价")
            confidence *= 0.9
        
        if warnings:
            recommendations.append("建议结合多个平台评价综合判断")
            recommendations.append("关注评价的详细程度和时间分布")
        
        verified_fields.append(VerifiedField(
            field_name="review_authenticity",
            value={
                "total_count": sample_count,
                "sources": list(sources),
                "suspicious_count": suspicious_count
            },
            sources=[DataSource(name=s) for s in sources],
            confidence=confidence,
            status=VerificationStatus.VERIFIED if confidence > 0.5 else VerificationStatus.UNVERIFIED,
            notes=warnings
        ))
        
        return VerificationResult(
            data_type="review_data",
            overall_confidence=confidence,
            status=VerificationStatus.VERIFIED if confidence > 0.5 else VerificationStatus.UNVERIFIED,
            verified_fields=verified_fields,
            missing_fields=[],
            conflicting_fields=[],
            warnings=warnings,
            recommendations=recommendations
        )
    
    def verify_salary_data(self, salary_data: List[Dict[str, Any]]) -> VerificationResult:
        """
        验证薪资数据的真实性
        
        Args:
            salary_data: 薪资数据列表
            
        Returns:
            验证结果
        """
        verified_fields = []
        warnings = []
        recommendations = []
        
        # 检查样本量
        sample_count = len(salary_data)
        if sample_count < 3:
            warnings.append(f"薪资样本量严重不足（仅{sample_count}条）")
            confidence = 0.15
        elif sample_count < 10:
            warnings.append(f"薪资样本量有限（{sample_count}条）")
            confidence = 0.45
        else:
            confidence = 0.7
        
        # 检查异常值
        outlier_count = 0
        for item in salary_data:
            salary_min = item.get("salary_min") or item.get("min_salary", 0)
            salary_max = item.get("salary_max") or item.get("max_salary", 0)
            
            # 检查薪资范围
            if salary_max > 0:
                if salary_max > self.ANOMALY_THRESHOLDS["salary_monthly_max"]:
                    warnings.append(f"发现异常高薪: {salary_max}")
                    outlier_count += 1
                if salary_max < self.ANOMALY_THRESHOLDS["salary_monthly_min"]:
                    warnings.append(f"发现异常低薪: {salary_max}")
                    outlier_count += 1
            
            # 检查范围合理性
            if salary_min > salary_max:
                warnings.append(f"薪资范围不合理: min({salary_min}) > max({salary_max})")
                confidence *= 0.9
        
        if outlier_count > sample_count * 0.1:
            confidence *= 0.8
        
        # 检查数据来源
        sources = set()
        for item in salary_data:
            source = item.get("source")
            if source:
                sources.add(source)
        
        if len(sources) < 2:
            recommendations.append("建议增加薪资数据来源以提高可信度")
        
        verified_fields.append(VerifiedField(
            field_name="salary_authenticity",
            value={
                "total_count": sample_count,
                "sources": list(sources),
                "outlier_count": outlier_count
            },
            sources=[DataSource(name=s) for s in sources],
            confidence=confidence,
            status=VerificationStatus.VERIFIED if confidence > 0.4 else VerificationStatus.UNVERIFIED,
            notes=warnings
        ))
        
        return VerificationResult(
            data_type="salary_data",
            overall_confidence=confidence,
            status=VerificationStatus.VERIFIED if confidence > 0.4 else VerificationStatus.UNVERIFIED,
            verified_fields=verified_fields,
            missing_fields=[],
            conflicting_fields=[],
            warnings=warnings,
            recommendations=recommendations
        )
    
    def calculate_confidence_score(
        self,
        source_trust: float,
        sample_size: int,
        data_freshness_days: int,
        cross_validation: bool = False
    ) -> float:
        """
        计算综合置信度得分
        
        Args:
            source_trust: 数据源信任度 0-1
            sample_size: 样本数量
            data_freshness_days: 数据新鲜度（天数）
            cross_validation: 是否通过交叉验证
            
        Returns:
            综合置信度得分 0-1
        """
        # 样本量评分
        if sample_size >= 100:
            sample_score = 1.0
        elif sample_size >= 30:
            sample_score = 0.8
        elif sample_size >= 10:
            sample_score = 0.6
        elif sample_size >= 5:
            sample_score = 0.4
        else:
            sample_score = 0.2
        
        # 时效性评分
        if data_freshness_days <= 7:
            freshness_score = 1.0
        elif data_freshness_days <= 30:
            freshness_score = 0.9
        elif data_freshness_days <= 90:
            freshness_score = 0.7
        elif data_freshness_days <= 180:
            freshness_score = 0.5
        elif data_freshness_days <= 365:
            freshness_score = 0.3
        else:
            freshness_score = 0.1
        
        # 交叉验证加分
        validation_bonus = 0.1 if cross_validation else 0.0
        
        # 综合计算（权重：来源40% + 样本30% + 时效30%）
        confidence = (
            source_trust * 0.4 +
            sample_score * 0.3 +
            freshness_score * 0.3 +
            validation_bonus
        )
        
        return min(confidence, 1.0)
    
    def detect_fabrication(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        检测疑似编造的数据
        
        Args:
            data: 待检测数据
            
        Returns:
            疑似编造的问题列表
        """
        issues = []
        
        # 检查注册资本
        capital = data.get("registered_capital", "")
        if capital:
            capital_num = self._parse_number(capital)
            if capital_num > self.ANOMALY_THRESHOLDS["registered_capital_max"]:
                issues.append({
                    "field": "registered_capital",
                    "value": capital,
                    "issue": "注册资本异常高",
                    "severity": "high"
                })
            if capital_num < self.ANOMALY_THRESHOLDS["registered_capital_min"] and capital_num > 0:
                issues.append({
                    "field": "registered_capital",
                    "value": capital,
                    "issue": "注册资本异常低",
                    "severity": "medium"
                })
        
        # 检查员工人数
        employee_count = data.get("employee_count", "")
        if employee_count:
            count = self._parse_number(employee_count)
            if count > self.ANOMALY_THRESHOLDS["employee_count_max"]:
                issues.append({
                    "field": "employee_count",
                    "value": employee_count,
                    "issue": "员工人数异常高",
                    "severity": "high"
                })
        
        # 检查成立日期
        est_date = data.get("establishment_date", "")
        if est_date:
            try:
                date = datetime.fromisoformat(est_date.replace('Z', '+00:00'))
                if date > datetime.now():
                    issues.append({
                        "field": "establishment_date",
                        "value": est_date,
                        "issue": "成立日期在未来",
                        "severity": "critical"
                    })
                if date < datetime(1900, 1, 1):
                    issues.append({
                        "field": "establishment_date",
                        "value": est_date,
                        "issue": "成立日期过于久远",
                        "severity": "medium"
                    })
            except:
                pass
        
        # 检查数据"过于完美"
        numeric_fields = ["registered_capital", "employee_count"]
        for field in numeric_fields:
            value = data.get(field)
            if value and self._is_round_number(value):
                issues.append({
                    "field": field,
                    "value": value,
                    "issue": "数值过于规整，可能存在人工处理",
                    "severity": "low"
                })
        
        return issues
    
    def _extract_field_data(self, info: Dict[str, Any], field_key: str) -> Optional[Dict[str, Any]]:
        """提取字段数据"""
        if field_key in info:
            field_value = info[field_key]
            if isinstance(field_value, dict):
                return field_value
            else:
                return {
                    "value": field_value,
                    "source": info.get("source", "未知"),
                    "source_url": info.get("source_url"),
                    "confidence": 0.5
                }
        return None
    
    def _verify_field(self, field_name: str, field_data: Dict[str, Any]) -> VerifiedField:
        """验证单个字段"""
        value = field_data.get("value")
        source_name = field_data.get("source", "未知")
        source_url = field_data.get("source_url")
        
        # 获取数据源信任度
        source_trust = self.SOURCE_TRUST_SCORES.get(source_name, 0.5)
        
        # 计算置信度
        confidence = field_data.get("confidence", 0.5)
        # 结合数据源信任度
        confidence = (confidence + source_trust) / 2
        
        # 检查数据时效性
        data_date = field_data.get("data_date")
        if data_date:
            try:
                date = datetime.fromisoformat(data_date.replace('Z', '+00:00'))
                age_days = (datetime.now() - date).days
                if age_days > 365:
                    confidence *= 0.8
            except:
                pass
        
        source = DataSource(
            name=source_name,
            url=source_url,
            trust_score=source_trust,
            data_date=data_date
        )
        
        return VerifiedField(
            field_name=field_name,
            value=value,
            sources=[source],
            confidence=confidence,
            status=VerificationStatus.VERIFIED if confidence > 0.5 else VerificationStatus.UNVERIFIED
        )
    
    def _check_anomaly(self, field_name: str, value: Any) -> Optional[str]:
        """检查异常值"""
        if field_name == "registered_capital":
            num = self._parse_number(value)
            if num > self.ANOMALY_THRESHOLDS["registered_capital_max"]:
                return "注册资本异常高"
            if num < self.ANOMALY_THRESHOLDS["registered_capital_min"] and num > 0:
                return "注册资本异常低"
        
        if field_name == "employee_count":
            num = self._parse_number(value)
            if num > self.ANOMALY_THRESHOLDS["employee_count_max"]:
                return "员工人数异常高"
        
        return None
    
    def _calculate_agreement(
        self,
        values_by_source: Dict[str, Any],
        field_name: str
    ) -> Tuple[float, bool, List[Dict[str, Any]]]:
        """计算一致性"""
        sources = list(values_by_source.keys())
        values = list(values_by_source.values())
        
        if len(values) < 2:
            return 1.0, True, []
        
        discrepancies = []
        agreements = []
        
        # 两两比较
        for i in range(len(sources)):
            for j in range(i + 1, len(sources)):
                source1, source2 = sources[i], sources[j]
                value1, value2 = values[i], values[j]
                
                similarity = self._calculate_similarity(value1, value2, field_name)
                agreements.append(similarity)
                
                if similarity < 0.8:
                    discrepancies.append({
                        "sources": [source1, source2],
                        "values": [str(value1), str(value2)],
                        "similarity": round(similarity, 4)
                    })
        
        if agreements:
            avg_agreement = sum(agreements) / len(agreements)
        else:
            avg_agreement = 1.0
        
        is_consistent = avg_agreement >= 0.8 and len(discrepancies) == 0
        
        return avg_agreement, is_consistent, discrepancies
    
    def _calculate_similarity(self, value1: Any, value2: Any, field_name: str) -> float:
        """计算两个值的相似度"""
        # 数值比较
        if isinstance(value1, (int, float)) and isinstance(value2, (int, float)):
            if value1 == value2:
                return 1.0
            max_val = max(abs(value1), abs(value2))
            if max_val == 0:
                return 1.0
            return 1.0 - abs(value1 - value2) / max_val
        
        # 字符串比较
        str1 = str(value1).lower().strip()
        str2 = str(value2).lower().strip()
        
        # 注册资本特殊处理
        if field_name == "registered_capital":
            num1 = self._parse_number(str1)
            num2 = self._parse_number(str2)
            if num1 > 0 and num2 > 0:
                max_val = max(num1, num2)
                return 1.0 - abs(num1 - num2) / max_val
        
        # 日期特殊处理
        if field_name == "establishment_date":
            # 尝试标准化日期格式后比较
            date1 = self._normalize_date(str1)
            date2 = self._normalize_date(str2)
            if date1 == date2:
                return 1.0
        
        if str1 == str2:
            return 1.0
        
        # 使用编辑距离
        from difflib import SequenceMatcher
        return SequenceMatcher(None, str1, str2).ratio()
    
    def _parse_number(self, value: Any) -> float:
        """解析数字"""
        if isinstance(value, (int, float)):
            return float(value)
        
        if isinstance(value, str):
            # 移除单位，提取数字
            match = re.search(r'(\d+\.?\d*)', value.replace(',', ''))
            if match:
                num = float(match.group(1))
                # 处理单位
                if '亿' in value:
                    num *= 100_000_000
                elif '万' in value:
                    num *= 10_000
                elif '千' in value:
                    num *= 1_000
                return num
        
        return 0.0
    
    def _normalize_date(self, date_str: str) -> str:
        """标准化日期"""
        formats = ["%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日", "%Y%m%d"]
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        return date_str
    
    def _is_round_number(self, value: Any) -> bool:
        """检查是否为规整数字（如10000, 5000）"""
        num = self._parse_number(value)
        if num > 0:
            # 检查是否为10的整数次幂的倍数
            str_num = str(int(num))
            if str_num.endswith("0000") or str_num.endswith("000"):
                return True
        return False


# 全局验证器实例
data_verification = DataVerification()


def verify_company_data(company_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：验证企业数据
    
    Args:
        company_data: 企业数据
        
    Returns:
        验证结果字典
    """
    result = data_verification.verify_company_info(company_data)
    return result.to_dict()


def cross_verify_sources(sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    便捷函数：多源交叉验证
    
    Args:
        sources: 各来源数据列表
        
    Returns:
        交叉验证结果
    """
    return data_verification.cross_verify(sources)


def detect_data_fabrication(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    便捷函数：检测数据编造
    
    Args:
        data: 待检测数据
        
    Returns:
        疑似编造问题列表
    """
    return data_verification.detect_fabrication(data)
