"""
MCP 工具扩展 V2
使用适配器模式，提供智能选择和 fallback 机制
"""
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.integrations.mcp_servers.adapters import (
    search_adapter,
    doc_gen_adapter,
    web_fetch_adapter,
    smart_search,
    smart_generate_pdf,
    smart_fetch,
)
from app.integrations.mcp_servers.manager import mcp_manager

logger = get_logger(__name__)


class MCPJobHuntingToolsV2:
    """
    MCP 求职工具集 V2
    智能选择和 fallback 机制
    """

    def __init__(self):
        self.adapters = {
            "search": search_adapter,
            "document": doc_gen_adapter,
            "fetch": web_fetch_adapter,
        }

    async def search_company(
        self,
        company_name: str,
        query_suffix: str = " 公司评价 薪资",
        prefer_mcp: bool = True,
    ) -> Dict[str, Any]:
        """
        搜索企业信息
        
        Args:
            company_name: 企业名称
            query_suffix: 查询后缀
            prefer_mcp: 是否优先使用 MCP
            
        Returns:
            搜索结果
        """
        query = f"{company_name}{query_suffix}"
        
        if prefer_mcp:
            result = await smart_search(query)
            if result.get("success"):
                return result
        
        # 直接使用原生搜索
        from app.services.company_search import search_companies
        native_result = await search_companies(query)
        
        return {
            "success": True,
            "data": native_result,
            "source": "native",
            "company_name": company_name,
            "query": query,
        }

    async def fetch_company_website(
        self,
        website_url: str,
        prefer_mcp: bool = True,
    ) -> Dict[str, Any]:
        """
        获取企业官网内容
        
        Args:
            website_url: 官网 URL
            prefer_mcp: 是否优先使用 MCP
            
        Returns:
            网页内容
        """
        if prefer_mcp:
            result = await smart_fetch(website_url)
            if result.get("success"):
                return result
        
        # 使用原生 browser_use
        from app.integrations.browser_use.automation import browser_use_integration
        result = await browser_use_integration.scrape_company_website(website_url)
        
        return {
            "success": result.get("success", False),
            "data": result.get("data"),
            "source": "native",
            "url": website_url,
        }

    async def generate_report_pdf(
        self,
        markdown_content: str,
        output_path: str,
        prefer_mcp: bool = True,
    ) -> Dict[str, Any]:
        """
        生成 PDF 报告
        
        Args:
            markdown_content: Markdown 内容
            output_path: 输出路径
            prefer_mcp: 是否优先使用 MCP
            
        Returns:
            生成结果
        """
        if prefer_mcp:
            result = await smart_generate_pdf(markdown_content, output_path)
            if result.get("success"):
                logger.info("pdf_generated_with_mcp", output_path=output_path)
                return result
        
        # 使用原生生成器
        from app.services.report.generator import report_generator
        
        # 创建临时报告对象
        report = {
            "content": markdown_content,
            "company_name": "report",
            "generated_at": "",
        }
        
        result = report_generator.export_to_pdf(report, output_path)
        
        return {
            "success": result.get("success", False),
            "file_path": result.get("file_path") or output_path,
            "source": "native",
        }

    async def analyze_company_with_git(
        self,
        repo_url: str,
    ) -> Dict[str, Any]:
        """
        分析企业 GitHub 开源项目
        
        Args:
            repo_url: GitHub 仓库 URL
            
        Returns:
            分析结果
        """
        # Git MCP 没有重复的原生实现，直接使用 MCP
        if not mcp_manager.is_available:
            return {
                "success": False,
                "error": "MCP not available",
            }
        
        # 确保 git MCP 已连接
        from app.integrations.mcp_servers.presets_optimized import get_preset_server
        config = get_preset_server("git")
        
        if not mcp_manager.is_server_connected("git"):
            await mcp_manager.connect_server(
                server_name="git",
                command=config["command"],
                args=config["args"],
                env=config.get("env", {})
            )
        
        # 提取仓库路径
        repo_path = repo_url.replace("https://github.com/", "").replace(".git", "")
        
        try:
            # 获取 commit 历史
            log_result = await mcp_manager.call_tool(
                "git",
                "git_log",
                {"repo_path": repo_path, "max_count": 100}
            )
            
            # 获取仓库状态
            status_result = await mcp_manager.call_tool(
                "git",
                "git_status",
                {"repo_path": repo_path}
            )
            
            return {
                "success": True,
                "repo_url": repo_url,
                "log": log_result.get("result"),
                "status": status_result.get("result"),
                "source": "mcp-git",
            }
        except Exception as e:
            logger.error("git_analysis_failed", repo=repo_url, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }

    async def save_to_knowledge_graph(
        self,
        company_name: str,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        保存企业信息到知识图谱
        
        Args:
            company_name: 企业名称
            data: 企业数据
            
        Returns:
            保存结果
        """
        # Memory MCP 没有重复的原生实现
        if not mcp_manager.is_available:
            return {
                "success": False,
                "error": "MCP not available",
            }
        
        from app.integrations.mcp_servers.presets_optimized import get_preset_server
        config = get_preset_server("memory")
        
        if not mcp_manager.is_server_connected("memory"):
            await mcp_manager.connect_server(
                server_name="memory",
                command=config["command"],
                args=config["args"],
                env=config.get("env", {})
            )
        
        try:
            # 创建节点
            result = await mcp_manager.call_tool(
                "memory",
                "open_nodes",
                {
                    "names": [company_name],
                    "data": data,
                }
            )
            
            return {
                "success": True,
                "company": company_name,
                "result": result.get("result"),
                "source": "mcp-memory",
            }
        except Exception as e:
            logger.error("knowledge_graph_save_failed", company=company_name, error=str(e))
            return {
                "success": False,
                "error": str(e),
            }

    def get_adapter_status(self) -> Dict[str, Any]:
        """获取适配器状态"""
        return {
            "search": {
                "name": search_adapter.service_name,
                "connected": search_adapter._connected,
            },
            "document": {
                "name": doc_gen_adapter.service_name,
                "connected": doc_gen_adapter._connected,
            },
            "fetch": {
                "name": web_fetch_adapter.service_name,
                "connected": web_fetch_adapter._connected,
            },
            "mcp_available": mcp_manager.is_available,
        }


# 全局实例
mcp_job_tools_v2 = MCPJobHuntingToolsV2()
