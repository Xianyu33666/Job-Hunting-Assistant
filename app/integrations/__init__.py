"""
集成模块初始化
"""
from app.integrations.manager import IntegrationManager, integration_manager

# 导出各个子模块
from app.integrations.markitdown import (
    MarkItDownIntegration,
    markitdown_integration,
)
from app.integrations.gpt_researcher import (
    GPTResearcherIntegration,
    gpt_researcher_integration,
)
from app.integrations.browser_use import (
    BrowserUseIntegration,
    browser_use_integration,
)
from app.integrations.docling import (
    DoclingIntegration,
    docling_integration,
)
from app.integrations.mcp_servers import (
    mcp_manager,
    mcp_job_tools_v2,
    PRESET_SERVERS_OPTIMIZED,
    get_preset_server,
    get_preset_servers,
    list_preset_servers,
    JOB_HUNTING_RECOMMENDED,
)

__all__ = [
    # 管理器
    "IntegrationManager",
    "integration_manager",
    
    # MarkItDown
    "MarkItDownIntegration",
    "markitdown_integration",
    
    # GPT-Researcher
    "GPTResearcherIntegration",
    "gpt_researcher_integration",
    
    # Browser-Use
    "BrowserUseIntegration",
    "browser_use_integration",
    
    # Docling
    "DoclingIntegration",
    "docling_integration",
    
    # MCP
    "mcp_manager",
    "mcp_job_tools_v2",
    "PRESET_SERVERS_OPTIMIZED",
    "get_preset_server",
    "get_preset_servers",
    "list_preset_servers",
    "JOB_HUNTING_RECOMMENDED",
]
