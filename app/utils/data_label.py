"""
数据标签系统 - 为数据添加可信度标签
"""
from dataclasses import dataclass, field as dc_field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from app.config.data_sources import get_source_trust_level
from app.core.logging import get_logger

logger = get_logger(__name__)


class DataLabelType(str, Enum):
    """数据标签类型"""
    VERIFIED = "verified"           # 已验证
    OFFICIAL = "official"           # 官方数据
    ESTIMATED = "estimated"         # 估算值
    REFERENCE = "reference"         # 参考信息
    OUTDATED = "outdated"           # 可能过期
    UNVERIFIED = "unverified"       # 待验证
    CONFLICT = "conflict"           # 数据冲突
    SUSPICIOUS = "suspicious"       # 可疑数据


@dataclass
class DataLabel:
    """数据标签"""
    type: DataLabelType
    text: str
    icon: str
    color: str
    description: str
    priority: int  # 显示优先级


class DataLabelManager:
    """
    数据标签管理器
    """
    
    LABELS = {
        DataLabelType.VERIFIED: DataLabel(
            type=DataLabelType.VERIFIED,
            text="已验证",
            icon="✓",
            color="#10b981",
            description="多源数据一致，已通过验证",
            priority=1
        ),
        DataLabelType.OFFICIAL: DataLabel(
            type=DataLabelType.OFFICIAL,
            text="官方数据",
            icon="★",
            color="#3b82f6",
            description="来自官方权威数据源",
            priority=2
        ),
        DataLabelType.ESTIMATED: DataLabel(
            type=DataLabelType.ESTIMATED,
            text="估算值",
            icon="~",
            color="#f59e0b",
            description="基于样本数据估算，仅供参考",
            priority=3
        ),
        DataLabelType.REFERENCE: DataLabel(
            type=DataLabelType.REFERENCE,
            text="参考信息",
            icon="?",
            color="#6b7280",
            description="来自非官方来源，仅供参考",
            priority=4
        ),
        DataLabelType.OUTDATED: DataLabel(
            type=DataLabelType.OUTDATED,
            text="可能过期",
            icon="!",
            color="#f97316",
            description="数据发布时间较久，可能已过时",
            priority=5
        ),
        DataLabelType.UNVERIFIED: DataLabel(
            type=DataLabelType.UNVERIFIED,
            text="待验证",
            icon="⚠",
            color="#eab308",
            description="单源数据，未经交叉验证",
            priority=6
        ),
        DataLabelType.CONFLICT: DataLabel(
            type=DataLabelType.CONFLICT,
            text="数据冲突",
            icon="⚡",
            color="#ef4444",
            description="多源数据存在冲突，需人工核实",
            priority=7
        ),
        DataLabelType.SUSPICIOUS: DataLabel(
            type=DataLabelType.SUSPICIOUS,
            text="可疑数据",
            icon="⚠",
            color="#dc2626",
            description="检测到异常，数据可能不可靠",
            priority=8
        ),
    }
    
    @classmethod
    def get_label(cls, data_item: Dict[str, Any]) -> Dict:
        """
        根据数据属性返回标签
        """
        source = data_item.get("source", "unknown")
        sources = data_item.get("sources", [source])
        update_time = data_item.get("update_time") or data_item.get("collection_time")
        sample_count = data_item.get("sample_count", 0)
        has_anomaly = data_item.get("has_anomaly", False)
        source_conflict = data_item.get("source_conflict", False)
        
        # 检查异常
        if has_anomaly:
            return cls._label_to_dict(cls.LABELS[DataLabelType.SUSPICIOUS])
        
        # 检查冲突
        if source_conflict:
            return cls._label_to_dict(cls.LABELS[DataLabelType.CONFLICT])
        
        # 检查来源等级
        trust_level = get_source_trust_level(source)
        
        # 一级来源 + 多源一致 = 已验证
        if trust_level == 1 and len(sources) > 1:
            return cls._label_to_dict(cls.LABELS[DataLabelType.VERIFIED])
        
        # 一级来源 = 官方
        if trust_level == 1:
            return cls._label_to_dict(cls.LABELS[DataLabelType.OFFICIAL])
        
        # 检查时效性
        if update_time:
            if isinstance(update_time, str):
                try:
                    update_time = datetime.fromisoformat(update_time.replace('Z', '+00:00'))
                except:
                    update_time = None
            
            if update_time and (datetime.now() - update_time) > timedelta(days=365):
                return cls._label_to_dict(cls.LABELS[DataLabelType.OUTDATED])
        
        # 检查样本量
        if sample_count >= 100:
            return cls._label_to_dict(cls.LABELS[DataLabelType.ESTIMATED])
        
        # 三级来源
        if trust_level >= 3:
            return cls._label_to_dict(cls.LABELS[DataLabelType.REFERENCE])
        
        # 默认：待验证
        return cls._label_to_dict(cls.LABELS[DataLabelType.UNVERIFIED])
    
    @classmethod
    def _label_to_dict(cls, label: DataLabel) -> Dict:
        """将标签对象转换为字典"""
        return {
            "type": label.type.value,
            "text": label.text,
            "icon": label.icon,
            "color": label.color,
            "description": label.description,
            "priority": label.priority,
            "full_text": f"{label.icon} {label.text}"
        }


# 便捷函数
def get_data_label(data_item: Dict[str, Any]) -> Dict:
    """获取数据标签的便捷函数"""
    return DataLabelManager.get_label(data_item)


def get_field_label(field_name: str, data: Dict[str, Any]) -> Dict:
    """获取字段标签的便捷函数"""
    return DataLabelManager.get_label_for_field(field_name, data)


def format_label(label: Dict, show_icon: bool = True) -> str:
    """格式化标签的便捷函数"""
    return DataLabelManager.format_label_text(label, show_icon)
