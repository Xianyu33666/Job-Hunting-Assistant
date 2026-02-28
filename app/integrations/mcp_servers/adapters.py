"""
MCP 服务适配器
提供原生代码与 MCP 服务之间的适配层，实现智能选择和 fallback 机制
"""
import asyncio
from typing import Any, Dict, List, Optional, Callable
from functools import wraps

from app.core.logging import get_logger
from app.integrations.mcp_servers.manager import mcp_manager
from app.integrations.mcp_servers.presets_optimized import get_preset_server

logger = get_logger(__name__)


class MCPServiceAdapter:
    """
    MCP 服务适配器基类
    提供统一的 MCP 服务调用接口，包含 fallback 机制
    """
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self._connected = False
    
    async def ensure_connected(self) -> bool:
        """确保 MCP 服务已连接"""
        if self._connected:
            return True
        
        if not mcp_manager.is_available:
            return False
        
        if mcp_manager.is_server_connected(self.service_name):
            self._connected = True
            return True
        
        # 尝试连接
        config = get_preset_server(self.service_name)
        if not config:
            return False
        
        try:
            result = await mcp_manager.connect_server(
                server_name=self.service_name,
                command=config["command"],
                args=config["args"],
                env=config.get("env", {})
            )
            self._connected = result.get("success", False)
            return self._connected
        except Exception as e:
            logger.warning(f"mcp_connect_failed", service=self.service_name, error=str(e))
            return False
    
    async def call_with_fallback(
        self,
        tool_name: str,
        params: Dict[str, Any],
        fallback_fn: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        调用 MCP 工具，失败时使用 fallback
        
        Args:
            tool_name: MCP 工具名称
            params: 工具参数
            fallback_fn: 失败时的回调函数
            
        Returns:
            调用结果
        """
        # 尝试 MCP
        if await self.ensure_connected():
            try:
                result = await mcp_manager.call_tool(
                    self.service_name,
                    tool_name,
                    params
                )
                if isinstance(result, dict) and result.get("success"):
                    return {
                        "success": True,
                        "data": result.get("result"),
                        "source": "mcp",
                        "service": self.service_name
                    }
            except Exception as e:
                logger.warning(
                    "mcp_call_failed",
                    service=self.service_name,
                    tool=tool_name,
                    error=str(e)
                )
        
        # Fallback
        if fallback_fn:
            try:
                if asyncio.iscoroutinefunction(fallback_fn):
                    result = await fallback_fn()
                else:
                    result = fallback_fn()
                
                # 如果结果是字典且包含 success 字段，直接使用
                if isinstance(result, dict) and "success" in result:
                    return result
                
                return {
                    "success": True,
                    "data": result,
                    "source": "fallback",
                    "fallback_type": "native"
                }
            except Exception as e:
                logger.error("fallback_failed", error=str(e))
        
        return {
            "success": False,
            "error": f"MCP service {self.service_name} unavailable and no fallback",
            "source": "none"
        }


class SearchAdapter(MCPServiceAdapter):
    """搜索服务适配器 - 提供 MCP 搜索与原生搜索的统一接口"""
    
    def __init__(self):
        super().__init__("brave-search")
        self.backends = ["brave-search", "tavily"]  # 可用的 MCP 搜索后端
    
    async def search(
        self,
        query: str,
        native_search_fn: Optional[Callable] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        执行搜索，优先使用 MCP，失败时回退到原生搜索
        
        Args:
            query: 搜索查询
            native_search_fn: 原生搜索函数
            **kwargs: 额外参数
            
        Returns:
            搜索结果
        """
        # 尝试 MCP 搜索
        for backend in self.backends:
            self.service_name = backend
            config = get_preset_server(backend)
            
            if not config:
                continue
            
            # 检查是否有 API Key
            env = config.get("env", {})
            if any(not v for v in env.values() if "KEY" in str(v).upper()):
                continue
            
            result = await self.call_with_fallback(
                tool_name=config["tools"][0],
                params={"query": query, **kwargs},
                fallback_fn=None  # 我们将在下面手动调用 fallback
            )
            
            if result.get("success") and result.get("source") == "mcp":
                return result
        
        # 所有 MCP 失败，使用原生搜索
        if native_search_fn:
            return await self.call_with_fallback(
                tool_name="",
                params={},
                fallback_fn=lambda: native_search_fn(query, **kwargs)
            )
        
        return {
            "success": False,
            "error": "No search backend available",
            "source": "none"
        }


class DocumentGenerationAdapter(MCPServiceAdapter):
    """文档生成适配器 - MCP 文档生成与原生生成的统一接口"""
    
    def __init__(self):
        super().__init__("mcp-md-pdf")
    
    async def generate_pdf(
        self,
        markdown_content: str,
        output_path: str,
        native_generate_fn: Optional[Callable] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成 PDF，优先使用 MCP，失败时回退到原生生成
        
        Args:
            markdown_content: Markdown 内容
            output_path: 输出路径
            native_generate_fn: 原生生成函数
            **kwargs: 额外参数
            
        Returns:
            生成结果
        """
        result = await self.call_with_fallback(
            tool_name="convert_markdown_to_pdf",
            params={
                "markdown": markdown_content,
                "output_path": output_path,
                **kwargs
            },
            fallback_fn=lambda: native_generate_fn(markdown_content, output_path) if native_generate_fn else None
        )
        
        return result
    
    async def generate_word(
        self,
        markdown_content: str,
        output_path: str,
        native_generate_fn: Optional[Callable] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成 Word 文档"""
        result = await self.call_with_fallback(
            tool_name="convert_markdown_to_word",
            params={
                "markdown": markdown_content,
                "output_path": output_path,
                **kwargs
            },
            fallback_fn=lambda: native_generate_fn(markdown_content, output_path) if native_generate_fn else None
        )
        
        return result


class WebFetchAdapter(MCPServiceAdapter):
    """网页抓取适配器 - 智能选择 MCP fetch 或原生 browser_use"""
    
    def __init__(self):
        super().__init__("fetch")
    
    async def fetch_url(
        self,
        url: str,
        use_native: bool = False,
        native_fetch_fn: Optional[Callable] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        抓取网页内容
        
        Args:
            url: 目标 URL
            use_native: 强制使用原生实现
            native_fetch_fn: 原生抓取函数
            **kwargs: 额外参数
            
        Returns:
            抓取结果
        """
        # 如果强制使用原生
        if use_native and native_fetch_fn:
            result = await native_fetch_fn(url, **kwargs)
            return {
                "success": True,
                "data": result,
                "source": "native",
                "forced": True
            }
        
        # 尝试 MCP fetch
        result = await self.call_with_fallback(
            tool_name="fetch_url",
            params={"url": url, **kwargs},
            fallback_fn=lambda: native_fetch_fn(url, **kwargs) if native_fetch_fn else None
        )
        
        return result


# 全局适配器实例
search_adapter = SearchAdapter()
doc_gen_adapter = DocumentGenerationAdapter()
web_fetch_adapter = WebFetchAdapter()


async def smart_search(query: str, **kwargs) -> Dict[str, Any]:
    """智能搜索 - 自动选择最佳后端"""
    from app.services.company_search import search_companies
    
    # 尝试 MCP 搜索
    for backend in search_adapter.backends:
        search_adapter.service_name = backend
        config = get_preset_server(backend)
        
        if not config:
            continue
        
        try:
            result = await search_adapter.call_with_fallback(
                tool_name=config["tools"][0],
                params={"query": query, **kwargs},
                fallback_fn=None
            )
            
            if result.get("success") and result.get("source") == "mcp":
                return result
        except Exception as e:
            logger.debug(f"mcp_search_failed", backend=backend, error=str(e))
    
    # 所有 MCP 失败，使用原生搜索
    try:
        native_result = await search_companies(query)
        return {
            "success": True,
            "data": native_result,
            "source": "native",
            "query": query,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "source": "native",
        }


async def smart_generate_pdf(markdown: str, output_path: str, **kwargs) -> Dict[str, Any]:
    """智能生成 PDF"""
    from app.services.report.generator import report_generator
    
    return await doc_gen_adapter.generate_pdf(
        markdown_content=markdown,
        output_path=output_path,
        native_generate_fn=report_generator.export_to_pdf,
        **kwargs
    )


async def smart_fetch(url: str, **kwargs) -> Dict[str, Any]:
    """智能网页抓取"""
    from app.integrations.browser_use.automation import browser_use_integration
    
    async def native_fetch(url: str, **kwargs):
        result = await browser_use_integration.execute_custom_task(
            task=f"Fetch content from {url}"
        )
        return result.get("data")
    
    return await web_fetch_adapter.fetch_url(
        url=url,
        native_fetch_fn=native_fetch,
        **kwargs
    )
