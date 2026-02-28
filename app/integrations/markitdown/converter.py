"""
MarkItDown 集成模块
用于文档格式转换：PDF/DOCX/PPTX/XLSX/图片 → Markdown
"""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from app.core.logging import get_logger

logger = get_logger(__name__)


class MarkItDownIntegration:
    """MarkItDown集成类"""
    
    def __init__(self):
        self._converter = None
        self._available = False
        self._init_error = None
        
    def initialize(self) -> bool:
        """初始化MarkItDown转换器"""
        try:
            from markitdown import MarkItDown
            
            self._converter = MarkItDown()
            self._available = True
            logger.info("markitdown_initialized")
            return True
            
        except ImportError as e:
            self._init_error = f"MarkItDown not installed: {e}"
            logger.warning("markitdown_not_installed", error=str(e))
            return False
        except Exception as e:
            self._init_error = str(e)
            logger.error("markitdown_init_failed", error=str(e))
            return False
    
    @property
    def is_available(self) -> bool:
        """检查是否可用"""
        return self._available
    
    def convert_document(
        self,
        file_path: Union[str, Path],
        output_format: str = "markdown"
    ) -> Dict[str, Any]:
        """
        转换文档为Markdown
        
        Args:
            file_path: 文件路径
            output_format: 输出格式 (markdown/text/html)
            
        Returns:
            转换结果
        """
        if not self._available:
            return {
                "success": False,
                "error": self._init_error or "MarkItDown not available",
                "content": None
            }
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                    "content": None
                }
            
            # 执行转换
            result = self._converter.convert(str(file_path))
            
            # 根据输出格式处理
            if output_format == "text":
                content = result.text_content
            elif output_format == "html":
                # MarkItDown主要输出markdown，需要额外转换
                import markdown
                content = markdown.markdown(result.text_content)
            else:  # markdown
                content = result.text_content
            
            logger.info(
                "markitdown_conversion_success",
                file=str(file_path),
                format=output_format,
                content_length=len(content) if content else 0
            )
            
            return {
                "success": True,
                "error": None,
                "content": content,
                "metadata": {
                    "file_path": str(file_path),
                    "file_name": file_path.name,
                    "file_size": file_path.stat().st_size,
                    "output_format": output_format
                }
            }
            
        except Exception as e:
            logger.error(
                "markitdown_conversion_failed",
                file=str(file_path),
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "content": None
            }
    
    def convert_batch(
        self,
        file_paths: List[Union[str, Path]],
        output_format: str = "markdown"
    ) -> List[Dict[str, Any]]:
        """批量转换文档"""
        results = []
        for file_path in file_paths:
            result = self.convert_document(file_path, output_format)
            results.append(result)
        return results

    async def _generate_pdf_async(self, full_html: str, output_path: str) -> bool:
        """异步生成PDF的辅助方法"""
        from playwright.async_api import async_playwright

        try:
            async with async_playwright() as p:
                # 优先使用 Chromium，如果不可用则使用系统中的 Edge 浏览器
                try:
                    browser = await p.chromium.launch()
                except Exception:
                    # 如果 Chromium 不可用，使用系统中的 Edge 浏览器
                    try:
                        browser = await p.chromium.launch(channel='msedge')
                    except Exception as e:
                        logger.warning("browser_launch_failed", error=str(e))
                        return False
                page = await browser.new_page()
                # 设置内容时指定编码
                await page.set_content(full_html, encoding='utf-8')
                await page.pdf(
                    path=output_path,
                    format='A4',
                    margin={
                        'top': '2cm',
                        'bottom': '2cm',
                        'left': '2cm',
                        'right': '2cm'
                    }
                )
                await browser.close()
                return True
        except Exception as e:
            logger.error("playwright_pdf_generation_failed", error=str(e))
            return False

    def convert_to_pdf(
        self,
        markdown_content: str,
        output_path: Union[str, Path],
        style: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        将Markdown转换为PDF
        
        Args:
            markdown_content: Markdown内容
            output_path: 输出PDF路径
            style: CSS样式
            
        Returns:
            转换结果
        """
        try:
            import markdown
            
            # Markdown转HTML
            html_content = markdown.markdown(
                markdown_content,
                extensions=['tables', 'fenced_code', 'toc', 'nl2br']
            )
            
            # 添加样式
            default_style = """
            <style>
            @page { margin: 2cm; }
            body { 
                font-family: "Segoe UI", "Microsoft YaHei", Arial, sans-serif; 
                line-height: 1.6; 
                color: #333;
                max-width: 100%;
            }
            h1 { 
                color: #333; 
                border-bottom: 2px solid #007bff; 
                padding-bottom: 10px;
                page-break-before: always;
            }
            h1:first-of-type { page-break-before: auto; }
            h2 { 
                color: #555; 
                border-bottom: 1px solid #ddd; 
                padding-bottom: 5px;
                margin-top: 30px;
            }
            h3 { color: #666; }
            table { 
                border-collapse: collapse; 
                width: 100%; 
                margin: 15px 0;
            }
            th, td { 
                border: 1px solid #ddd; 
                padding: 8px; 
                text-align: left; 
            }
            th { 
                background-color: #f2f2f2; 
                font-weight: bold;
            }
            code { 
                background-color: #f4f4f4; 
                padding: 2px 4px; 
                border-radius: 3px; 
                font-family: Consolas, monospace;
            }
            pre { 
                background-color: #f4f4f4; 
                padding: 10px; 
                border-radius: 5px; 
                overflow-x: auto; 
                border-left: 3px solid #007bff;
            }
            blockquote {
                border-left: 3px solid #007bff;
                margin: 15px 0;
                padding: 10px 20px;
                background-color: #f9f9f9;
            }
            ul, ol { margin: 10px 0; padding-left: 30px; }
            li { margin: 5px 0; }
            </style>
            """
            
            # 构建完整HTML
            full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>企业调研报告</title>
    {default_style}
</head>
<body>
    {html_content}
</body>
</html>"""
            
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 方法1：尝试使用pdfkit（如果wkhtmltopdf已安装）
            try:
                import pdfkit
                pdfkit.from_string(full_html, str(output_path))

                logger.info(
                    "pdf_generation_success_pdfkit",
                    output_path=str(output_path)
                )

                return {
                    "success": True,
                    "error": None,
                    "output_path": str(output_path),
                    "method": "pdfkit"
                }
            except ImportError as pdfkit_error:
                # pdfkit未安装
                logger.warning("pdfkit_not_installed", error=str(pdfkit_error))
                pdfkit_error_msg = "pdfkit未安装，请运行: pip install pdfkit"
            except OSError as pdfkit_error:
                # wkhtmltopdf未安装或不在PATH中
                logger.warning("wkhtmltopdf_not_found", error=str(pdfkit_error))
                pdfkit_error_msg = "wkhtmltopdf未安装或不在系统PATH中，请访问 https://wkhtmltopdf.org/downloads.html 下载安装"
            except Exception as pdfkit_error:
                logger.warning("pdfkit_failed", error=str(pdfkit_error))
                pdfkit_error_msg = str(pdfkit_error)

            # 方法2：使用Playwright生成PDF（异步API）
            try:
                import asyncio
                import concurrent.futures

                # 使用线程池执行器来运行异步代码
                # 这样可以避免事件循环冲突
                def run_async_pdf():
                    return asyncio.run(
                        self._generate_pdf_async(full_html, str(output_path))
                    )

                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(run_async_pdf)
                    success = future.result()

                if not success:
                    raise RuntimeError("Playwright PDF生成失败")

                logger.info(
                    "pdf_generation_success_playwright",
                    output_path=str(output_path)
                )

                return {
                    "success": True,
                    "error": None,
                    "output_path": str(output_path),
                    "method": "playwright"
                }

            except ImportError as playwright_error:
                logger.error("playwright_not_installed", error=str(playwright_error))
                raise Exception(
                    "PDF生成失败: 缺少必要的系统依赖。\n"
                    "请安装以下依赖之一:\n"
                    "1. wkhtmltopdf: https://wkhtmltopdf.org/downloads.html\n"
                    "   安装后确保添加到系统PATH\n"
                    "2. playwright: pip install playwright && playwright install chromium"
                )
            except Exception as playwright_error:
                logger.error("playwright_failed", error=str(playwright_error))
                raise Exception(
                    f"PDF生成失败: {pdfkit_error_msg}, playwright错误({playwright_error})"
                )
            
        except Exception as e:
            logger.error("pdf_generation_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "output_path": None
            }
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return [
            ".pdf", ".docx", ".doc", ".pptx", ".ppt",
            ".xlsx", ".xls", ".csv", ".json", ".xml",
            ".html", ".htm", ".txt", ".md",
            ".png", ".jpg", ".jpeg", ".tiff", ".bmp",
            ".wav", ".mp3"
        ]


# 全局实例
markitdown_integration = MarkItDownIntegration()
