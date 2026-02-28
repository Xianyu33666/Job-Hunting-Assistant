"""
交叉验证工具 - 多源数据交叉验证
"""
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple, Union

from app.config.data_sources import get_source_trust_level
from app.core.logging import get_logger

logger = get_logger(__name__)


class CrossVerification:
    """
    多源交叉验证
    
    使用示例:
        verifier = CrossVerification()
        result = verifier.merge_sources([
            {"source": "aic", "name": "阿里巴巴", "capital": "100万"},
            {"source": "tianyancha", "name": "阿里巴巴集团", "capital": "100万元"},
        ])
    """
    
    # 一致性阈值
    EXACT_MATCH = 1.0
    HIGH_SIMILARITY = 0.9
    MEDIUM_SIMILARITY = 0.7
    
    # 字段权重（用于计算整体可信度）
    FIELD_WEIGHTS = {
        "name": 0.25,
        "legal_person": 0.15,
        "registered_capital": 0.15,
        "establishment_date": 0.15,
        "credit_code": 0.20,
        "status": 0.10,
    }
    
    @staticmethod
    def merge_sources(sources_data: List[Dict[str, Any]]) -> Dict:
        """
        合并多源数据
        
        策略:
        1. 一级来源数据优先
        2. 多源一致的数据置信度高
        3. 多源冲突的数据标记待验证
        4. 单源数据标注来源
        
        Args:
            sources_data: 多源数据列表，每项必须包含"source"字段
            
        Returns:
            {
                "merged_data": dict,
                "conflicts": list,
                "confidence": float,
                "sources_used": list,
                "verification_notes": list
            }
        """
        if not sources_data:
            return {
                "merged_data": {},
                "conflicts": [],
                "confidence": 0.0,
                "sources_used": [],
                "verification_notes": ["无数据源"]
            }
        
        if len(sources_data) == 1:
            data = sources_data[0].copy()
            source = data.get("source", "unknown")
            return {
                "merged_data": data,
                "conflicts": [],
                "confidence": get_source_trust_level(source) * 0.8,
                "sources_used": [source],
                "verification_notes": ["单源数据，建议交叉验证"]
            }
        
        # 按信任度排序数据源
        sorted_sources = sorted(
            sources_data,
            key=lambda x: get_source_trust_level(x.get("source", "")),
            reverse=True
        )
        
        # 获取所有字段
        all_fields = set()
        for data in sorted_sources:
            all_fields.update(data.keys())
        all_fields.discard("source")
        
        merged_data = {"sources": []}
        conflicts = []
        verification_notes = []
        
        # 逐个字段合并
        for field in all_fields:
            values = []
            for data in sorted_sources:
                if field in data and data[field] is not None:
                    values.append({
                        "source": data.get("source", "unknown"),
                        "value": data[field]
                    })
            
            if not values:
                continue
            
            # 检测冲突
            if len(values) >= 2:
                is_conflict, conflict_info = CrossVerification._detect_field_conflict(
                    field, values
                )
                
                if is_conflict:
                    conflicts.append(conflict_info)
                    # 选择高信任度的值
                    best_value = CrossVerification._select_best_value(values)
                    merged_data[field] = best_value["value"]
                    verification_notes.append(
                        f"{field}存在多源冲突，已选择{best_value['source']}的数据"
                    )
                else:
                    # 多源一致，使用第一个（已按信任度排序）
                    merged_data[field] = values[0]["value"]
            else:
                # 单源数据
                merged_data[field] = values[0]["value"]
                if len(sorted_sources) > 1:
                    verification_notes.append(
                        f"{field}仅来自{values[0]['source']}"
                    )
        
        # 记录使用的数据源
        sources_used = list(set(
            d.get("source", "unknown") for d in sorted_sources
        ))
        merged_data["sources"] = sources_used
        
        # 计算整体可信度
        confidence = CrossVerification._calculate_overall_confidence(
            merged_data, conflicts, sources_used
        )
        
        return {
            "merged_data": merged_data,
            "conflicts": conflicts,
            "confidence": round(confidence, 2),
            "sources_used": sources_used,
            "verification_notes": verification_notes
        }
    
    @staticmethod
    def detect_conflict(values: List[Any], tolerance: float = 0.0) -> bool:
        """
        检测数据冲突
        
        Args:
            values: 待比较的值列表
            tolerance: 数值型数据的容差比例（如0.1表示10%）
            
        Returns:
            是否存在冲突
        """
        if len(values) < 2:
            return False
        
        # 归一化值以便比较
        normalized = [CrossVerification._normalize_value(v) for v in values]
        
        # 两两比较
        for i in range(len(normalized)):
            for j in range(i + 1, len(normalized)):
                similarity = CrossVerification._calculate_similarity(
                    normalized[i], normalized[j]
                )
                
                # 对于数值，考虑容差
                if tolerance > 0 and isinstance(values[i], (int, float)):
                    if isinstance(values[j], (int, float)):
                        diff_ratio = abs(values[i] - values[j]) / max(abs(values[i]), 1)
                        if diff_ratio > tolerance:
                            return True
                        continue
                
                if similarity < CrossVerification.MEDIUM_SIMILARITY:
                    return True
        
        return False
    
    @staticmethod
    def verify_consistency(data_list: List[Dict[str, Any]], 
                          key_fields: List[str]) -> Dict:
        """
        验证多份数据的一致性
        
        Args:
            data_list: 数据列表
            key_fields: 关键字段列表
            
        Returns:
            {
                "consistent": bool,
                "agreement_scores": {field: score},
                "inconsistent_fields": [str]
            }
        """
        if len(data_list) < 2:
            return {
                "consistent": True,
                "agreement_scores": {},
                "inconsistent_fields": []
            }
        
        agreement_scores = {}
        inconsistent_fields = []
        
        for field in key_fields:
            values = [
                d.get(field) for d in data_list 
                if d.get(field) is not None
            ]
            
            if len(values) < 2:
                continue
            
            # 计算该字段的一致性得分
            score = CrossVerification._calculate_field_consistency(values)
            agreement_scores[field] = round(score, 2)
            
            if score < CrossVerification.MEDIUM_SIMILARITY:
                inconsistent_fields.append(field)
        
        return {
            "consistent": len(inconsistent_fields) == 0,
            "agreement_scores": agreement_scores,
            "inconsistent_fields": inconsistent_fields
        }
    
    @staticmethod
    def _detect_field_conflict(field: str, 
                                values: List[Dict]) -> Tuple[bool, Dict]:
        """检测单个字段的冲突"""
        raw_values = [v["value"] for v in values]
        
        # 归一化
        normalized = [CrossVerification._normalize_value(v) for v in raw_values]
        
        # 检查是否全部相同
        if len(set(normalized)) == 1:
            return False, {}
        
        # 两两比较
        discrepancies = []
        for i in range(len(values)):
            for j in range(i + 1, len(values)):
                sim = CrossVerification._calculate_similarity(
                    normalized[i], normalized[j]
                )
                if sim < CrossVerification.MEDIUM_SIMILARITY:
                    discrepancies.append({
                        "source1": values[i]["source"],
                        "source2": values[j]["source"],
                        "value1": raw_values[i],
                        "value2": raw_values[j],
                        "similarity": round(sim, 2)
                    })
        
        if discrepancies:
            return True, {
                "field": field,
                "discrepancies": discrepancies,
                "severity": "high" if len(discrepancies) > 1 else "medium"
            }
        
        return False, {}
    
    @staticmethod
    def _select_best_value(values: List[Dict]) -> Dict:
        """选择最佳值（基于来源信任度）"""
        return max(
            values,
            key=lambda x: get_source_trust_level(x["source"])
        )
    
    @staticmethod
    def _calculate_overall_confidence(merged_data: Dict, 
                                       conflicts: List,
                                       sources_used: List[str]) -> float:
        """计算整体可信度"""
        # 基础信任度（基于数据源）
        source_scores = [
            get_source_trust_level(s) for s in sources_used
        ]
        base_trust = max(source_scores) if source_scores else 0.5
        
        # 数据源数量加成
        source_bonus = min(0.1 * (len(sources_used) - 1), 0.2)
        
        # 冲突惩罚
        conflict_penalty = len(conflicts) * 0.15
        
        # 字段完整度
        key_fields = CrossVerification.FIELD_WEIGHTS.keys()
        present_fields = sum(
            1 for f in key_fields if f in merged_data and merged_data[f]
        )
        completeness = present_fields / len(key_fields)
        
        confidence = (base_trust + source_bonus - conflict_penalty) * completeness
        return max(0.0, min(1.0, confidence))
    
    @staticmethod
    def _calculate_field_consistency(values: List[Any]) -> float:
        """计算字段一致性得分"""
        if len(values) < 2:
            return 1.0
        
        normalized = [CrossVerification._normalize_value(v) for v in values]
        
        # 计算所有两两相似度的平均值
        similarities = []
        for i in range(len(normalized)):
            for j in range(i + 1, len(normalized)):
                sim = CrossVerification._calculate_similarity(
                    normalized[i], normalized[j]
                )
                similarities.append(sim)
        
        return sum(similarities) / len(similarities) if similarities else 1.0
    
    @staticmethod
    def _normalize_value(value: Any) -> str:
        """归一化值以便比较"""
        if value is None:
            return ""
        
        value_str = str(value).strip().lower()
        
        # 移除常见单位
        units = ["元", "万元", "亿元", "人民币", "¥", " "]
        for unit in units:
            value_str = value_str.replace(unit, "")
        
        # 移除公司后缀
        suffixes = ["有限公司", "有限责任公司", "股份有限公司", "股份公司", "集团"]
        for suffix in suffixes:
            value_str = value_str.replace(suffix, "")
        
        return value_str.strip()
    
    @staticmethod
    def _calculate_similarity(value1: Any, value2: Any) -> float:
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
        
        if str1 == str2:
            return 1.0
        
        return SequenceMatcher(None, str1, str2).ratio()


# 便捷函数
def merge_data_sources(sources_data: List[Dict[str, Any]]) -> Dict:
    """合并多源数据的便捷函数"""
    return CrossVerification.merge_sources(sources_data)


def check_data_consistency(data_list: List[Dict[str, Any]], 
                           key_fields: List[str]) -> Dict:
    """检查数据一致性的便捷函数"""
    return CrossVerification.verify_consistency(data_list, key_fields)
