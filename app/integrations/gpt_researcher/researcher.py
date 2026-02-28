"""
GPT-Researcher 集成模块
用于深度企业调研和报告生成
"""
import os
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GPTResearcherIntegration:
    """GPT-Researcher集成类"""
    
    def __init__(self):
        self._available = False
        self._init_error = None
        self.default_report_type = "research_report"
        
    def initialize(self) -> bool:
        """初始化GPT-Researcher"""
        try:
            # 设置必要的环境变量
            if settings.TAVILY_API_KEY:
                os.environ["TAVILY_API_KEY"] = settings.TAVILY_API_KEY
            
            if settings.OPENAI_API_KEY:
                os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
            
            # 导入并测试
            from gpt_researcher import GPTResearcher
            
            self._available = True
            logger.info("gpt_researcher_initialized")
            return True
            
        except ImportError as e:
            self._init_error = f"GPT-Researcher not installed: {e}"
            logger.warning("gpt_researcher_not_installed", error=str(e))
            return False
        except Exception as e:
            self._init_error = str(e)
            logger.error("gpt_researcher_init_failed", error=str(e))
            return False
    
    @property
    def is_available(self) -> bool:
        """检查是否可用"""
        return self._available
    
    async def research_company(
        self,
        company_name: str,
        report_type: str = "research_report",
        source: str = "web",
        focus_areas: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        深度调研企业
        
        Args:
            company_name: 企业名称
            report_type: 报告类型 (research_report/detailed_report)
            source: 数据来源 (web/local)
            focus_areas: 关注领域列表
            
        Returns:
            调研结果
        """
        if not self._available:
            return {
                "success": False,
                "error": self._init_error or "GPT-Researcher not available",
                "report": None,
                "sources": []
            }
        
        try:
            from gpt_researcher import GPTResearcher
            
            # 构建查询
            focus_text = ""
            if focus_areas:
                focus_text = f"，重点关注：{', '.join(focus_areas)}"
            
            query = f"{company_name} 企业调研分析{focus_text}"
            
            logger.info(
                "gpt_researcher_starting",
                company=company_name,
                report_type=report_type
            )
            
            # 创建Researcher实例
            # Note: GPTResearcher v0.x 使用 report_source 而非 source
            researcher = GPTResearcher(
                query=query,
                report_type=report_type,
                report_source=source
            )
            
            # 执行调研
            research_result = await researcher.conduct_research()
            
            # 生成报告
            report = await researcher.write_report()
            
            # 获取使用的来源
            sources = researcher.get_source_urls()
            
            logger.info(
                "gpt_researcher_completed",
                company=company_name,
                report_length=len(report) if report else 0,
                source_count=len(sources)
            )
            
            return {
                "success": True,
                "error": None,
                "report": report,
                "sources": sources,
                "metadata": {
                    "company_name": company_name,
                    "report_type": report_type,
                    "focus_areas": focus_areas,
                    "source_count": len(sources)
                }
            }
            
        except Exception as e:
            logger.error(
                "gpt_researcher_failed",
                company=company_name,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e),
                "report": None,
                "sources": []
            }
    
    async def research_with_mcp(
        self,
        query: str,
        mcp_configs: List[Dict[str, Any]],
        report_type: str = "research_report"
    ) -> Dict[str, Any]:
        """
        使用MCP进行调研
        
        Args:
            query: 查询内容
            mcp_configs: MCP配置列表
            report_type: 报告类型
            
        Returns:
            调研结果
        """
        if not self._available:
            return {
                "success": False,
                "error": "GPT-Researcher not available",
                "report": None
            }
        
        try:
            from gpt_researcher import GPTResearcher
            
            # 设置MCP环境变量
            os.environ["RETRIEVER"] = "tavily,mcp"
            
            researcher = GPTResearcher(
                query=query,
                report_type=report_type,
                mcp_configs=mcp_configs
            )
            
            research_result = await researcher.conduct_research()
            report = await researcher.write_report()
            
            return {
                "success": True,
                "error": None,
                "report": report,
                "metadata": {
                    "query": query,
                    "mcp_configs": [cfg.get("name") for cfg in mcp_configs]
                }
            }
            
        except Exception as e:
            logger.error("gpt_researcher_mcp_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "report": None
            }
    
    async def deep_research(
        self,
        topic: str,
        breadth: int = 3,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        深度研究模式
        
        Args:
            topic: 研究主题
            breadth: 广度（并行搜索数）
            depth: 深度（递归层数）
            
        Returns:
            研究结果
        """
        if not self._available:
            return {
                "success": False,
                "error": "GPT-Researcher not available",
                "report": None
            }
        
        try:
            # 深度研究使用 deep_report 类型
            from gpt_researcher import GPTResearcher
            
            researcher = GPTResearcher(
                query=topic,
                report_type="deep_report"
            )
            
            research_result = await researcher.conduct_research()
            report = await researcher.write_report()
            
            logger.info(
                "deep_research_completed",
                topic=topic,
                report_length=len(report) if report else 0
            )
            
            return {
                "success": True,
                "error": None,
                "report": report,
                "metadata": {
                    "topic": topic,
                    "breadth": breadth,
                    "depth": depth
                }
            }
            
        except Exception as e:
            logger.error("deep_research_failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "report": None
            }
    
    def get_report_types(self) -> List[Dict[str, str]]:
        """获取支持的报告类型"""
        return [
            {
                "type": "research_report",
                "name": "研究报告",
                "description": "标准研究报告，适合一般调研"
            },
            {
                "type": "detailed_report",
                "name": "详细报告",
                "description": "更详细的报告，包含更多背景信息"
            },
            {
                "type": "deep_report",
                "name": "深度报告",
                "description": "递归深度研究，探索子主题"
            }
        ]


# 全局实例
gpt_researcher_integration = GPTResearcherIntegration()
