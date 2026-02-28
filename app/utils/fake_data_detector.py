"""
虚假数据检测工具 - 检测可疑和虚假数据
"""
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class DetectionReport:
    """检测结果报告"""
    is_suspicious: bool
    risk_level: str  # "low", "medium", "high", "critical"
    trust_score: float  # 0-1
    anomalies: List[Dict] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class FakeDataDetector:
    """
    虚假数据检测器
    
    检测可疑模式:
    - 纯数字过长（可能是乱码）
    - 包含测试相关词汇
    - 单字符或无意义内容
    - 异常时间戳
    - 不合理的数值
    """
    
    # 可疑模式正则
    SUSPICIOUS_PATTERNS = [
        (r"^\d{10,}$", "纯数字过长，可能是乱码"),
        (r"test|测试|example|示例|demo|草稿", "包含测试相关词汇"),
        (r"^.$|^.{20,}$", "单字符或过长内容"),
        (r"^\s*$", "空白内容"),
        (r"(.)\1{5,}", "包含大量重复字符"),
        (r"[a-zA-Z0-9]{20,}", "过长无意义字符序列"),
    ]
    
    # 虚假招聘关键词
    FAKE_JOB_KEYWORDS = [
        "高薪诚聘", "轻松月入", "上不封顶", "日赚", "周结",
        "无需经验", "躺着赚钱", "动动手指", "零风险", "稳赚不赔",
        "绝对真实", "100%保证", "无责底薪", "保底工资",
    ]
    
    # 可疑企业名称模式
    SUSPICIOUS_COMPANY_PATTERNS = [
        r"^\d+$",  # 纯数字
        r"^test",  # 以test开头
        r"临时|测试|演示",  # 包含临时/测试/演示
    ]
    
    # 数值合理性阈值
    REASONABLE_LIMITS = {
        "employee_count": {"min": 1, "max": 2_000_000},
        "registered_capital": {"min": 0, "max": 100_000_000_000},  # 1000亿
        "salary_min": {"min": 1000, "max": 500_000},
        "salary_max": {"min": 1000, "max": 1_000_000},
        "company_age": {"min": 0, "max": 200},
    }
    
    @classmethod
    def is_suspicious(cls, value: str) -> bool:
        """
        检测可疑数据
        
        Args:
            value: 待检测的值
            
        Returns:
            是否可疑
        """
        if not value or not isinstance(value, str):
            return True
        
        value = str(value).strip()
        
        for pattern, reason in cls.SUSPICIOUS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return True
        
        return False
    
    @classmethod
    def check_data_freshness(cls, data_time: datetime) -> Dict:
        """
        检查数据时效性
        
        Args:
            data_time: 数据时间
            
        Returns:
            {
                "fresh": bool,
                "age_days": int,
                "status": str,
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
                "fresh": age_days <= 365,
                "age_days": age_days,
                "status": "normal",
                "warning": None
            }
            
            if age_days < 0:
                result["status"] = "future"
                result["warning"] = "数据时间在未来，可能系统错误"
            elif age_days > 365 * 2:
                result["status"] = "expired"
                result["warning"] = f"数据已过期{age_days}天，可靠性存疑"
            elif age_days > 365:
                result["status"] = "outdated"
                result["warning"] = f"数据较旧({age_days}天)，建议更新"
            elif age_days > 180:
                result["status"] = "aging"
                result["warning"] = f"数据已有一段时间({age_days}天)"
            
            return result
            
        except Exception as e:
            logger.warning("freshness_check_error", error=str(e))
            return {
                "fresh": False,
                "age_days": -1,
                "status": "unknown",
                "warning": "无法验证数据时效性"
            }
    
    @classmethod
    def detect_company_data(cls, data: Dict[str, Any]) -> DetectionReport:
        """
        检测企业数据
        
        Args:
            data: 企业数据字典
            
        Returns:
            检测报告
        """
        anomalies = []
        warnings = []
        
        # 检查企业名称
        name = data.get("name") or data.get("company_name", "")
        if name:
            if cls.is_suspicious(name):
                anomalies.append({
                    "field": "name",
                    "type": "suspicious_format",
                    "message": "企业名称格式可疑"
                })
            
            for pattern in cls.SUSPICIOUS_COMPANY_PATTERNS:
                if re.search(pattern, str(name)):
                    anomalies.append({
                        "field": "name",
                        "type": "suspicious_pattern",
                        "message": f"企业名称匹配可疑模式: {pattern}"
                    })
        else:
            anomalies.append({
                "field": "name",
                "type": "missing_required",
                "message": "缺少企业名称"
            })
        
        # 检查注册资本
        capital = data.get("registered_capital", "")
        if capital:
            capital_num = cls._parse_number(capital)
            limits = cls.REASONABLE_LIMITS["registered_capital"]
            if capital_num > limits["max"]:
                anomalies.append({
                    "field": "registered_capital",
                    "type": "unreasonable_value",
                    "message": f"注册资本异常高: {capital}"
                })
        
        # 检查员工数
        employees = data.get("employee_count")
        if employees:
            emp_num = cls._parse_number(employees)
            limits = cls.REASONABLE_LIMITS["employee_count"]
            if emp_num > limits["max"]:
                anomalies.append({
                    "field": "employee_count",
                    "type": "unreasonable_value",
                    "message": f"员工数异常: {employees}"
                })
        
        # 检查成立日期
        est_date = data.get("establishment_date")
        if est_date:
            try:
                if isinstance(est_date, str):
                    dt = datetime.fromisoformat(est_date.replace('Z', '+00:00'))
                    if dt > datetime.now():
                        anomalies.append({
                            "field": "establishment_date",
                            "type": "future_date",
                            "message": "成立日期在未来"
                        })
                    elif dt.year < 1900:
                        anomalies.append({
                            "field": "establishment_date",
                            "type": "unreasonable_date",
                            "message": "成立日期早于1900年"
                        })
            except:
                warnings.append("成立日期格式无法解析")
        
        # 计算风险等级
        risk_level = cls._calculate_risk_level(anomalies)
        trust_score = cls._calculate_trust_score(anomalies, len(data))
        
        # 生成建议
        recommendations = cls._generate_recommendations(anomalies, risk_level)
        
        return DetectionReport(
            is_suspicious=len(anomalies) > 0,
            risk_level=risk_level,
            trust_score=trust_score,
            anomalies=anomalies,
            warnings=warnings,
            recommendations=recommendations
        )
    
    @classmethod
    def detect_salary_data(cls, data: Dict[str, Any]) -> DetectionReport:
        """检测薪资数据"""
        anomalies = []
        warnings = []
        
        salary_min = data.get("salary_min")
        salary_max = data.get("salary_max")
        
        if salary_min is not None and salary_max is not None:
            limits = cls.REASONABLE_LIMITS["salary_min"]
            
            # 检查范围合理性
            if salary_min > salary_max:
                anomalies.append({
                    "field": "salary_range",
                    "type": "inconsistent_range",
                    "message": "薪资最小值大于最大值"
                })
            
            # 检查数值合理性
            if salary_min < limits["min"]:
                anomalies.append({
                    "field": "salary_min",
                    "type": "unreasonable_value",
                    "message": f"薪资过低: {salary_min}"
                })
            
            if salary_max > limits["max"]:
                anomalies.append({
                    "field": "salary_max",
                    "type": "unreasonable_value",
                    "message": f"薪资过高: {salary_max}"
                })
            
            # 检查跨度
            if salary_min > 0:
                ratio = salary_max / salary_min
                if ratio > 10:
                    warnings.append(f"薪资跨度较大({ratio:.1f}倍)，可能包含不同级别")
        
        # 样本量检查
        sample_count = data.get("sample_count", 0)
        if sample_count < 5:
            warnings.append("样本量较小，数据代表性可能不足")
        
        risk_level = cls._calculate_risk_level(anomalies)
        trust_score = cls._calculate_trust_score(anomalies, len(data))
        recommendations = cls._generate_recommendations(anomalies, risk_level)
        
        return DetectionReport(
            is_suspicious=len(anomalies) > 0,
            risk_level=risk_level,
            trust_score=trust_score,
            anomalies=anomalies,
            warnings=warnings,
            recommendations=recommendations
        )
    
    @classmethod
    def detect_review_data(cls, data: Dict[str, Any]) -> DetectionReport:
        """检测评价数据"""
        anomalies = []
        warnings = []
        
        # 检查评分分布
        rating_dist = data.get("rating_distribution")
        if rating_dist and isinstance(rating_dist, dict):
            total = sum(rating_dist.values())
            if total > 0:
                # 检查极端评分
                five_star = rating_dist.get(5, 0)
                one_star = rating_dist.get(1, 0)
                
                if five_star / total > 0.9:
                    anomalies.append({
                        "field": "rating_distribution",
                        "type": "suspicious_distribution",
                        "message": "90%以上为5星，可能存在刷评"
                    })
                
                if one_star / total > 0.7:
                    anomalies.append({
                        "field": "rating_distribution",
                        "type": "suspicious_distribution",
                        "message": "70%以上为1星，可能存在恶意差评"
                    })
        
        # 检查样本量
        sample_count = data.get("sample_count") or data.get("total_reviews", 0)
        if sample_count < 10:
            warnings.append("评价样本量较小")
        
        # 检查时间分布
        time_dist = data.get("time_distribution")
        if time_dist and isinstance(time_dist, dict):
            values = list(time_dist.values())
            if values and sum(values) > 0:
                max_ratio = max(values) / sum(values)
                if max_ratio > 0.6:
                    anomalies.append({
                        "field": "time_distribution",
                        "type": "suspicious_pattern",
                        "message": "评价时间过于集中，可能存在批量操作"
                    })
        
        risk_level = cls._calculate_risk_level(anomalies)
        trust_score = cls._calculate_trust_score(anomalies, len(data))
        recommendations = cls._generate_recommendations(anomalies, risk_level)
        
        return DetectionReport(
            is_suspicious=len(anomalies) > 0,
            risk_level=risk_level,
            trust_score=trust_score,
            anomalies=anomalies,
            warnings=warnings,
            recommendations=recommendations
        )
    
    @classmethod
    def _parse_number(cls, value: Any) -> float:
        """解析数字"""
        if isinstance(value, (int, float)):
            return float(value)
        
        if isinstance(value, str):
            # 移除单位
            clean = value.replace(",", "").replace("，", "")
            match = re.search(r"(\d+\.?\d*)", clean)
            if match:
                num = float(match.group(1))
                # 处理单位
                if "亿" in clean:
                    num *= 100_000_000
                elif "万" in clean:
                    num *= 10_000
                return num
        
        return 0.0
    
    @classmethod
    def _calculate_risk_level(cls, anomalies: List[Dict]) -> str:
        """计算风险等级"""
        if not anomalies:
            return "low"
        
        critical_count = sum(
            1 for a in anomalies 
            if a.get("type") in ["future_date", "missing_required"]
        )
        
        if critical_count > 0:
            return "critical"
        
        high_count = sum(
            1 for a in anomalies 
            if a.get("type") in ["unreasonable_value", "suspicious_pattern"]
        )
        
        if high_count > 1:
            return "high"
        elif high_count == 1 or len(anomalies) > 2:
            return "medium"
        
        return "low"
    
    @classmethod
    def _calculate_trust_score(cls, anomalies: List[Dict], 
                               data_size: int) -> float:
        """计算可信度得分"""
        base_score = 0.9
        
        # 异常惩罚
        severity_weights = {
            "missing_required": 0.3,
            "future_date": 0.3,
            "unreasonable_value": 0.2,
            "suspicious_pattern": 0.15,
            "suspicious_format": 0.1,
            "inconsistent_range": 0.15,
        }
        
        for anomaly in anomalies:
            weight = severity_weights.get(anomaly.get("type", ""), 0.1)
            base_score -= weight
        
        # 数据完整度奖励
        if data_size >= 5:
            base_score += 0.05
        
        return round(max(0.0, min(1.0, base_score)), 2)
    
    @classmethod
    def _generate_recommendations(cls, anomalies: List[Dict], 
                                   risk_level: str) -> List[str]:
        """生成建议"""
        recommendations = []
        
        if risk_level == "critical":
            recommendations.append("数据存在严重异常，建议人工审核")
        elif risk_level == "high":
            recommendations.append("数据存在多项异常，建议谨慎使用")
        
        # 针对具体异常的建议
        anomaly_types = {a.get("type") for a in anomalies}
        
        if "missing_required" in anomaly_types:
            recommendations.append("补充必填字段信息")
        if "future_date" in anomaly_types:
            recommendations.append("核实日期数据准确性")
        if "unreasonable_value" in anomaly_types:
            recommendations.append("核实数值数据合理性")
        if "suspicious_pattern" in anomaly_types:
            recommendations.append("数据可能存在异常模式，建议进一步核查")
        
        if not recommendations:
            recommendations.append("数据通过基础异常检测")
        
        return recommendations


# 便捷函数
def detect_fake_data(value: str) -> bool:
    """检测数据是否可疑的便捷函数"""
    return FakeDataDetector.is_suspicious(value)


def check_freshness(data_time: datetime) -> Dict:
    """检查数据时效性的便捷函数"""
    return FakeDataDetector.check_data_freshness(data_time)
