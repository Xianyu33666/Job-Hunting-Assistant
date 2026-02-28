"""
Docling 集成模块初始化
"""
from app.integrations.docling.parser import (
    DoclingIntegration,
    docling_integration,
)

__all__ = ["DoclingIntegration", "docling_integration"]
