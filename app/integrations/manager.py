"""
集成管理器
统一管理所有第三方工具集成
"""
from typing import Any, Dict, List

from app.core.logging import get_logger

logger = get_logger(__name__)


class IntegrationManager:
    """集成管理器"""
    
    def __init__(self):
        self._integrations: Dict[str, Any] = {}
        self._status: Dict[str, bool] = {}
        
    async def initialize_all(self) -> Dict[str, bool]:
        """初始化所有集成"""
        logger.info("initializing_all_integrations")
        
        results = {}
        
        # 1. MarkItDown
        try:
            from app.integrations.markitdown import markitdown_integration
            results["markitdown"] = markitdown_integration.initialize()
            self._integrations["markitdown"] = markitdown_integration
        except Exception as e:
            logger.error("markitdown_init_error", error=str(e))
            results["markitdown"] = False
        
        # 2. GPT-Researcher
        try:
            from app.integrations.gpt_researcher import gpt_researcher_integration
            results["gpt_researcher"] = gpt_researcher_integration.initialize()
            self._integrations["gpt_researcher"] = gpt_researcher_integration
        except Exception as e:
            logger.error("gpt_researcher_init_error", error=str(e))
            results["gpt_researcher"] = False
        
        # 3. Browser-Use
        try:
            from app.integrations.browser_use import browser_use_integration
            results["browser_use"] = await browser_use_integration.initialize()
            self._integrations["browser_use"] = browser_use_integration
        except Exception as e:
            logger.error("browser_use_init_error", error=str(e))
            results["browser_use"] = False
        
        # 4. Docling
        try:
            from app.integrations.docling import docling_integration
            results["docling"] = docling_integration.initialize()
            self._integrations["docling"] = docling_integration
        except Exception as e:
            logger.error("docling_init_error", error=str(e))
            results["docling"] = False
        
        # 5. MCP Servers
        try:
            from app.integrations.mcp_servers import mcp_manager
            results["mcp"] = await mcp_manager.initialize()
            self._integrations["mcp"] = mcp_manager
        except Exception as e:
            logger.error("mcp_init_error", error=str(e))
            results["mcp"] = False
        
        self._status = results
        
        # 记录初始化结果
        success_count = sum(1 for v in results.values() if v)
        total_count = len(results)
        logger.info(
            "integrations_initialized",
            success=f"{success_count}/{total_count}",
            details=results
        )
        
        return results
    
    def get_status(self) -> Dict[str, Any]:
        """获取所有集成状态"""
        return {
            "integrations": self._status,
            "summary": {
                "total": len(self._status),
                "available": sum(1 for v in self._status.values() if v),
                "unavailable": sum(1 for v in self._status.values() if not v)
            }
        }
    
    def get_integration(self, name: str) -> Any:
        """获取特定集成实例"""
        return self._integrations.get(name)
    
    @property
    def markitdown(self):
        """获取MarkItDown集成"""
        return self._integrations.get("markitdown")
    
    @property
    def gpt_researcher(self):
        """获取GPT-Researcher集成"""
        return self._integrations.get("gpt_researcher")
    
    @property
    def browser_use(self):
        """获取Browser-Use集成"""
        return self._integrations.get("browser_use")
    
    @property
    def docling(self):
        """获取Docling集成"""
        return self._integrations.get("docling")
    
    @property
    def mcp(self):
        """获取MCP管理器"""
        return self._integrations.get("mcp")
    
    async def close_all(self):
        """关闭所有集成"""
        logger.info("closing_all_integrations")
        
        # 关闭Browser-Use
        if "browser_use" in self._integrations:
            try:
                await self._integrations["browser_use"].close()
            except Exception as e:
                logger.error("browser_use_close_error", error=str(e))
        
        # 关闭MCP
        if "mcp" in self._integrations:
            try:
                await self._integrations["mcp"].disconnect_all()
            except Exception as e:
                logger.error("mcp_close_error", error=str(e))
        
        logger.info("all_integrations_closed")


# 全局实例
integration_manager = IntegrationManager()
