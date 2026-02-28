"""
MCP Servers 管理器
统一管理所有MCP服务器连接
"""
import asyncio
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class MCPManager:
    """MCP服务器管理器"""
    
    def __init__(self):
        self._servers: Dict[str, Any] = {}
        self._available = False
        self._init_error = None
        
    async def initialize(self) -> bool:
        """初始化MCP管理器"""
        try:
            from mcp import ClientSession, StdioServerParameters
            
            self._available = True
            logger.info("mcp_manager_initialized")
            return True
            
        except ImportError as e:
            self._init_error = f"MCP SDK not installed: {e}"
            logger.warning("mcp_not_installed", error=str(e))
            return False
        except Exception as e:
            self._init_error = str(e)
            logger.error("mcp_init_failed", error=str(e))
            return False
    
    @property
    def is_available(self) -> bool:
        """检查 MCP 是否可用"""
        return self._available

    def is_server_connected(self, server_name: str) -> bool:
        """检查指定 MCP 服务器是否已连接"""
        return server_name in self._servers
    
    async def connect_server(
        self,
        server_name: str,
        command: str,
        args: List[str],
        env: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        连接到MCP服务器
        
        Args:
            server_name: 服务器名称
            command: 命令
            args: 参数
            env: 环境变量
            
        Returns:
            连接结果
        """
        if not self._available:
            return {
                "success": False,
                "error": "MCP not available"
            }
        
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
            
            server_params = StdioServerParameters(
                command=command,
                args=args,
                env=env
            )
            
            # 建立连接
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    # 初始化
                    await session.initialize()
                    
                    # 获取工具列表
                    tools = await session.list_tools()
                    
                    # 保存连接
                    self._servers[server_name] = {
                        "session": session,
                        "tools": tools,
                        "params": server_params
                    }
                    
                    logger.info(
                        "mcp_server_connected",
                        server=server_name,
                        tools_count=len(tools.tools) if tools else 0
                    )
                    
                    return {
                        "success": True,
                        "server_name": server_name,
                        "tools": [tool.name for tool in tools.tools] if tools else []
                    }
                    
        except Exception as e:
            logger.error(
                "mcp_server_connection_failed",
                server=server_name,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e)
            }
    
    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        调用MCP工具
        
        Args:
            server_name: 服务器名称
            tool_name: 工具名称
            arguments: 参数
            
        Returns:
            调用结果
        """
        if server_name not in self._servers:
            return {
                "success": False,
                "error": f"Server {server_name} not connected"
            }
        
        try:
            server = self._servers[server_name]
            session = server["session"]
            
            result = await session.call_tool(tool_name, arguments)
            
            return {
                "success": True,
                "result": result
            }
            
        except Exception as e:
            logger.error(
                "mcp_tool_call_failed",
                server=server_name,
                tool=tool_name,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e)
            }
    
    async def list_connected_servers(self) -> List[Dict[str, Any]]:
        """列出已连接的服务器"""
        return [
            {
                "name": name,
                "tools": [tool.name for tool in server["tools"].tools] if server["tools"] else []
            }
            for name, server in self._servers.items()
        ]
    
    async def disconnect_server(self, server_name: str) -> bool:
        """断开服务器连接"""
        if server_name in self._servers:
            try:
                # 关闭会话
                server = self._servers[server_name]
                if "session" in server:
                    await server["session"].close()
                
                del self._servers[server_name]
                logger.info("mcp_server_disconnected", server=server_name)
                return True
            except Exception as e:
                logger.error(
                    "mcp_server_disconnect_error",
                    server=server_name,
                    error=str(e)
                )
                return False
        return False
    
    async def disconnect_all(self):
        """断开所有服务器"""
        for server_name in list(self._servers.keys()):
            await self.disconnect_server(server_name)


# 全局实例
mcp_manager = MCPManager()
