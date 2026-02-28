"""
MCP Servers 扩展模块初始化

MCP (Model Context Protocol) 扩展模块
允许集成各种MCP服务器来扩展系统功能
"""
from app.integrations.mcp_servers.manager import mcp_manager
from app.integrations.mcp_servers.presets_optimized import (
    PRESET_SERVERS_OPTIMIZED,
    get_preset_server,
    get_preset_servers,
    list_preset_servers,
    JOB_HUNTING_RECOMMENDED,
)

# V2 适配器模块
from app.integrations.mcp_servers.adapters import (
    search_adapter,
    doc_gen_adapter,
    web_fetch_adapter,
    smart_search,
    smart_generate_pdf,
    smart_fetch,
)
from app.integrations.mcp_servers.tools_v2 import mcp_job_tools_v2

__all__ = [
    # 基础组件
    "mcp_manager",
    "mcp_job_tools_v2",  # 适配器版本
    
    # 预设配置
    "PRESET_SERVERS_OPTIMIZED",
    "get_preset_server",
    "get_preset_servers",
    "list_preset_servers",
    "JOB_HUNTING_RECOMMENDED",
    
    # 适配器
    "search_adapter",
    "doc_gen_adapter",
    "web_fetch_adapter",
    "smart_search",
    "smart_generate_pdf",
    "smart_fetch",
]
