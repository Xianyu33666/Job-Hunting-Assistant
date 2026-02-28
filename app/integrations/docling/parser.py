"""
Docling 集成模块
用于高级文档解析和结构化提取
"""
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from app.core.logging import get_logger

logger = get_logger(__name__)


class DoclingIntegration:
    """Docling集成类"""
    
    def __init__(self):
        self._converter = None
        self._available = False
        self._init_error = None
        
    def initialize(self) -> bool:
        """初始化Docling"""
        try:
            from docling.document_converter import DocumentConverter
            
            self._converter = DocumentConverter()
            self._available = True
            logger.info("docling_initialized")
            return True
            
        except ImportError as e:
            self._init_error = f"Docling not installed: {e}"
            logger.warning("docling_not_installed", error=str(e))
            return False
        except Exception as e:
            self._init_error = str(e)
            logger.error("docling_init_failed", error=str(e))
            return False
    
    @property
    def is_available(self) -> bool:
        """检查是否可用"""
        return self._available
    
    def parse_document(
        self,
        file_path: Union[str, Path],
        extract_tables: bool = True,
        extract_images: bool = False
    ) -> Dict[str, Any]:
        """
        解析文档
        
        Args:
            file_path: 文件路径
            extract_tables: 是否提取表格
            extract_images: 是否提取图片
            
        Returns:
            解析结果
        """
        if not self._available:
            return {
                "success": False,
                "error": self._init_error or "Docling not available",
                "content": None,
                "metadata": None
            }
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                    "content": None,
                    "metadata": None
                }
            
            # 执行转换
            result = self._converter.convert(str(file_path))
            document = result.document
            
            # 导出为不同格式
            markdown_content = document.export_to_markdown()
            
            # 提取元数据
            metadata = {
                "file_name": file_path.name,
                "file_size": file_path.stat().st_size,
                "file_type": file_path.suffix,
                "page_count": len(document.pages) if hasattr(document, 'pages') else 1
            }
            
            # 提取表格
            tables = []
            if extract_tables and hasattr(document, 'tables'):
                for table in document.tables:
                    tables.append({
                        "data": table.data if hasattr(table, 'data') else None,
                        "caption": table.caption if hasattr(table, 'caption') else None
                    })
            
            logger.info(
                "docling_parse_success",
                file=str(file_path),
                pages=metadata["page_count"],
                tables=len(tables)
            )
            
            return {
                "success": True,
                "error": None,
                "content": markdown_content,
                "metadata": metadata,
                "tables": tables if tables else None,
                "raw_document": document
            }
            
        except Exception as e:
            logger.error(
                "docling_parse_failed",
                file=str(file_path),
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "content": None,
                "metadata": None
            }
    
    def parse_job_description(
        self,
        file_path: Union[str, Path]
    ) -> Dict[str, Any]:
        """
        解析职位描述文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            解析结果，包含结构化JD信息
        """
        result = self.parse_document(file_path, extract_tables=True)
        
        if not result["success"]:
            return result
        
        # 尝试提取JD关键信息
        content = result["content"]
        
        # 这里可以添加JD特定的解析逻辑
        # 例如提取：职位名称、薪资范围、要求等
        
        jd_info = {
            "raw_content": content,
            "tables": result.get("tables"),
            "metadata": result["metadata"]
        }
        
        return {
            "success": True,
            "error": None,
            "data": jd_info
        }
    
    def parse_resume(
        self,
        file_path: Union[str, Path]
    ) -> Dict[str, Any]:
        """
        解析简历文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            解析结果，包含结构化简历信息
        """
        result = self.parse_document(file_path, extract_tables=False)
        
        if not result["success"]:
            return result
        
        content = result["content"]
        
        # 简历解析可以在这里添加更多逻辑
        # 例如：提取姓名、联系方式、工作经历、教育背景等
        
        resume_info = {
            "raw_content": content,
            "metadata": result["metadata"]
        }
        
        return {
            "success": True,
            "error": None,
            "data": resume_info
        }
    
    def batch_parse(
        self,
        file_paths: List[Union[str, Path]],
        **kwargs
    ) -> List[Dict[str, Any]]:
        """批量解析文档"""
        results = []
        for file_path in file_paths:
            result = self.parse_document(file_path, **kwargs)
            results.append(result)
        return results
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return [
            ".pdf",
            ".docx", ".doc",
            ".pptx", ".ppt",
            ".xlsx", ".xls",
            ".html", ".htm",
            ".png", ".jpg", ".jpeg", ".tiff", ".bmp",
            ".txt", ".md"
        ]
    
    def compare_with_markitdown(
        self,
        file_path: Union[str, Path]
    ) -> Dict[str, Any]:
        """
        对比Docling和MarkItDown的解析结果
        用于选择最佳解析方案
        """
        from app.integrations.markitdown import markitdown_integration
        
        # Docling解析
        docling_result = self.parse_document(file_path)
        
        # MarkItDown解析
        markitdown_result = markitdown_integration.convert_document(file_path)
        
        return {
            "docling": docling_result,
            "markitdown": markitdown_result,
            "comparison": {
                "docling_success": docling_result["success"],
                "markitdown_success": markitdown_result["success"],
                "docling_length": len(docling_result["content"]) if docling_result["content"] else 0,
                "markitdown_length": len(markitdown_result["content"]) if markitdown_result["content"] else 0
            }
        }


# 全局实例
docling_integration = DoclingIntegration()
