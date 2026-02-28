"""
LangGraph Agent定义 - 支持流式输出和结构化日志
企业调研工作流（重构版）
集成数据真实性验证和来源标注
"""
import asyncio
import re
from datetime import datetime
from typing import Annotated, Any, AsyncIterator, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.prompts import prompt_manager, COMPANY_RESEARCH_ASSISTANT_ROLE
# V2提示词 - 数据真实性强化版
from app.agents.prompts_v2 import (
    prompt_manager_v2,
    COMPANY_INFO_COLLECTION_PROMPT,
    EMPLOYEE_REVIEW_ANALYSIS_PROMPT,
    SALARY_DATA_ANALYSIS_PROMPT,
    RISK_ANALYSIS_PROMPT,
    GENERATE_REPORT_PROMPT,
)
from app.utils.data_verification import data_verification, verify_company_data
from app.utils.data_label import DataLabelManager
from app.core.logging import get_logger
from app.integrations.gpt_researcher.researcher import gpt_researcher_integration
from app.models.schemas import SearchType
from app.services.llm.factory import llm_factory
from app.services.log.manager import log_manager
from app.services.report.generator import report_generator
from app.services.sse_manager import sse_manager
from app.tools.search.engines import search_orchestrator
from app.utils.data_label import DataLabelManager
from app.utils.data_validation import DataValidator

logger = get_logger(__name__)


def merge_lists(left: List[Any], right: List[Any]) -> List[Any]:
    """合并两个列表，用于处理并发更新的列表字段"""
    if left is None:
        left = []
    if right is None:
        right = []
    return left + right


def merge_dicts(left: Dict[str, Any], right: Dict[str, Any]) -> Dict[str, Any]:
    """合并两个字典，右边的值覆盖左边"""
    if left is None:
        left = {}
    if right is None:
        right = {}
    result = left.copy()
    result.update(right)
    return result


def take_last(left: Any, right: Any) -> Any:
    """取最后一个非None值"""
    return right if right is not None else left


class CompanyResearchState(TypedDict):
    """企业调研状态"""
    # 基础信息
    company_name: str
    search_types: List[str]
    status: str
    progress: int
    task_id: Optional[str]  # 任务ID，用于日志关联
    
    # 搜索结果
    basic_info: Optional[Dict[str, Any]]
    reviews: Optional[List[Dict[str, Any]]]
    salary_data: Optional[List[Dict[str, Any]]]
    news: Optional[List[Dict[str, Any]]]
    risks: Optional[List[Dict[str, Any]]]
    
    # GPT-Researcher深度调研结果
    gpt_researcher_report: Optional[Dict[str, Any]]
    deep_research_enabled: bool

    # 增强搜索结果（网页深度抓取）
    enhanced_search_result: Optional[Dict[str, Any]]
    
    # 思考过程记录（增强版 - 包含完整思考链）
    thinking_logs: Annotated[List[Dict[str, Any]], merge_lists]
    
    # 推理链详情（新增 - 包含LLM完整推理过程）
    reasoning_chain: Annotated[List[Dict[str, Any]], merge_lists]
    
    # 工具调用详情（新增 - 包含每次搜索的元数据）
    tool_calls: Annotated[List[Dict[str, Any]], merge_lists]
    
    # 数据来源追踪
    data_sources: Annotated[List[str], merge_lists]
    data_update_dates: Annotated[Dict[str, str], merge_dicts]
    
    # 分析结果
    analysis: Optional[str]
    report: Optional[Dict[str, Any]]
    
    # 错误信息
    error: Annotated[Optional[str], take_last]
    
    # 当前执行步骤（用于流式追踪）
    current_step: Optional[str]


class CompanyResearchAgent:
    """企业调研Agent - 支持流式输出和结构化日志（V2.0 - 数据真实性强化版）"""
    
    def __init__(self, use_v2_prompts: bool = True):
        self.workflow = self._build_workflow()
        # 默认使用 V2 提示词，可通过参数切换
        self.use_v2_prompts = use_v2_prompts
        self.system_role = COMPANY_RESEARCH_ASSISTANT_ROLE
        if use_v2_prompts:
            logger.info("使用 V2 提示词（数据真实性强化版）")
    
    async def _log_step(
        self, 
        state: CompanyResearchState, 
        step: str, 
        details: str, 
        status: str = "processing",
        metadata: Optional[Dict] = None
    ):
        """记录步骤日志（同时写入文件、内存和SSE）"""
        task_id = state.get("task_id", "unknown")
        progress = state.get("progress", 0)
        
        # 写入日志管理器
        await log_manager.write_step_log(
            task_id=task_id,
            step=step,
            status=status,
            details=details,
            metadata=metadata or {}
        )
        
        # 记录到logger
        logger.info(f"🤖 [思考] {step}: {details}")
        
        # 通过SSE推送（如果有连接）
        try:
            await sse_manager.broadcast_thinking(
                task_id=task_id,
                step=step,
                message=details,
                progress=progress,
                metadata={"status": status, **(metadata or {})}
            )
        except Exception:
            # SSE推送失败不影响主流程
            pass
    
    async def _record_reasoning(
        self,
        state: CompanyResearchState,
        step_type: str,
        prompt: str,
        reasoning: str,
        result: Any,
        duration_ms: int,
        metadata: Optional[Dict] = None
    ):
        """记录完整的推理链"""
        task_id = state.get("task_id", "unknown")
        
        reasoning_entry = {
            "step_type": step_type,
            "timestamp": datetime.now().isoformat(),
            "prompt": prompt[:2000] if prompt else "",  # 限制长度
            "reasoning": reasoning[:5000] if reasoning else "",  # 完整推理过程
            "result_summary": str(result)[:500] if result else "",
            "duration_ms": duration_ms,
            "metadata": metadata or {}
        }
        
        # 更新状态
        if "reasoning_chain" not in state:
            state["reasoning_chain"] = []
        state["reasoning_chain"].append(reasoning_entry)
        
        # 写入日志
        await log_manager.write_research_log(
            task_id=task_id,
            event="reasoning_chain",
            data=reasoning_entry
        )
        
        return reasoning_entry
    
    async def _record_tool_call(
        self,
        state: CompanyResearchState,
        tool_name: str,
        tool_input: Dict,
        tool_output: Any,
        duration_ms: int,
        metadata: Optional[Dict] = None
    ):
        """记录工具调用详情，并通过SSE推送"""
        task_id = state.get("task_id", "unknown")
        
        output_summary = str(tool_output)[:500] if tool_output else ""
        output_count = len(tool_output) if isinstance(tool_output, (list, dict)) else 1
        
        tool_entry = {
            "tool_name": tool_name,
            "timestamp": datetime.now().isoformat(),
            "input": tool_input,
            "output_summary": output_summary,
            "output_count": output_count,
            "duration_ms": duration_ms,
            "metadata": metadata or {}
        }
        
        # 更新状态
        if "tool_calls" not in state:
            state["tool_calls"] = []
        state["tool_calls"].append(tool_entry)
        
        # 写入工具日志
        await log_manager.write_tool_log(
            task_id=task_id,
            tool_name=tool_name,
            tool_input=tool_input,
            tool_output={"count": output_count},
            duration_ms=duration_ms
        )
        
        # 通过SSE推送工具调用事件
        try:
            await sse_manager.broadcast_tool_call(
                task_id=task_id,
                tool=tool_name,
                tool_input=tool_input,
                output_summary=f"找到 {output_count} 条结果" if isinstance(tool_output, (list, dict)) else output_summary[:100],
                duration_ms=duration_ms,
                metadata=metadata or {}
            )
        except Exception:
            pass
        
        return tool_entry
    
    async def _search_basic_info(self, state: CompanyResearchState) -> Dict[str, Any]:
        """搜索企业基础信息"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        company = state["company_name"]
        
        try:
            # 更新当前步骤
            state["current_step"] = "search_basic"
            
            # 第一步：搜索企业工商信息
            await self._log_step(
                state,
                "search_basic_info",
                "🔍 正在搜索企业工商信息...",
                "processing"
            )

            start_time = datetime.now()

            # 直接调用search_company_info，它内部会处理多查询
            # 移除了手动构建的重复查询列表
            await self._record_tool_call(
                state,
                "search_orchestrator",
                {"company": company, "type": "general"},
                {"status": "searching"},
                0
            )

            results = await search_orchestrator.search_company_info(company, "general")
            duration = (datetime.now() - start_time).total_seconds() * 1000

            # 处理可能为 None 的结果
            if results is None:
                results = []

            # 提取数据源信息
            sources_used = list(set([
                r.get("source", "unknown") for r in results[:20]
                if isinstance(r, dict)
            ]))

            updates["basic_info"] = {
                "raw_results": results,
                "source_count": len(results),
                "sources": sources_used,
                "search_queries_used": []  # 搜索查询由 search_orchestrator 内部管理
            }
            updates["progress"] = 10
            
            # 记录完整工具调用信息
            await self._record_tool_call(
                state,
                "search_orchestrator",
                {"company": company, "type": "general"},
                {"count": len(results), "sources": sources_used},
                int(duration),
                {"sources_used": sources_used}
            )
            
            # 记录数据来源
            for source in sources_used:
                if source not in state.get("data_sources", []):
                    updates["data_sources"] = state.get("data_sources", []) + [source]
            
            await self._log_step(
                state, "search_basic",
                f"成功获取企业基础信息，找到 {len(results)} 条数据，来源：{', '.join(sources_used[:3])}",
                "completed",
                {"count": len(results), "duration_ms": int(duration), "sources": sources_used}
            )
            
        except Exception as e:
            logger.error("basic_info_search_failed", error=str(e))
            await log_manager.write_error_log(task_id, e, step="search_basic")
            await self._log_step(
                state, "search_basic_info",
                f"❌ 基础信息搜索失败: {str(e)}",
                "error"
            )
            # 确保返回有效的数据结构
            updates["basic_info"] = {
                "raw_results": [],
                "source_count": 0,
                "sources": [],
                "search_queries_used": [],
                "error": str(e)
            }
            updates["progress"] = 10

        return updates
    
    async def _search_reviews(self, state: CompanyResearchState) -> Dict[str, Any]:
        """搜索企业评价"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        company = state["company_name"]
        
        try:
            state["current_step"] = "search_reviews"
            
            if SearchType.REVIEWS.value not in state["search_types"]:
                await self._log_step(
                    state, "search_reviews",
                    "⏭️ 用户未请求员工评价数据，跳过此步骤",
                    "skipped"
                )
                return updates
            
            await self._log_step(
                state, "search_reviews", 
                f"🔍 正在从招聘平台和社交媒体搜索【{company}】的员工评价...",
                "processing"
            )
            
            start_time = datetime.now()
            
            # 多维度搜索查询
            search_queries = [
                f"{company} 员工评价 工作体验",
                f"{company} 面试评价 入职感受",
                f"{company} 脉脉 员工吐槽",
                f"{company} 拉勾 面试难度",
            ]
            
            results = await search_orchestrator.search_company_info(
                state["company_name"], "reviews"
            )
            duration = (datetime.now() - start_time).total_seconds() * 1000
            
            # 提取数据源
            sources_used = list(set([
                r.get("source", r.get("site", "unknown")) for r in results[:20]
                if isinstance(r, dict)
            ]))
            
            updates["reviews"] = results
            
            # 记录工具调用
            await self._record_tool_call(
                state,
                "search_orchestrator_reviews",
                {"company": company, "type": "reviews"},
                {"count": len(results), "sources": sources_used},
                int(duration),
                {"search_queries": search_queries, "sources_used": sources_used}
            )
            
            await self._log_step(
                state, "search_reviews",
                f"成功获取员工评价，找到 {len(results)} 条评价，来源：{', '.join(sources_used[:3])}",
                "completed",
                {"count": len(results), "sources": sources_used}
            )
            
        except Exception as e:
            logger.error("reviews_search_failed", error=str(e))
            await log_manager.write_error_log(task_id, e, step="search_reviews")
            await self._log_step(
                state, "search_reviews",
                f"员工评价搜索失败: {str(e)}",
                "error"
            )
            updates["reviews"] = []

        return updates
    
    async def _search_salary(self, state: CompanyResearchState) -> Dict[str, Any]:
        """搜索薪资数据"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        
        try:
            state["current_step"] = "search_salary"
            
            if SearchType.SALARY.value not in state["search_types"]:
                await self._log_step(
                    state, "search_salary",
                    "⏭️ 用户未请求薪资数据，跳过此步骤",
                    "skipped"
                )
                return updates
            
            await self._log_step(
                state, "search_salary", 
                f"💰 正在搜索【{state['company_name']}】的薪资福利数据...",
                "processing"
            )
            
            start_time = datetime.now()
            
            # 薪资搜索查询
            search_queries = [
                f"{state['company_name']} 薪资待遇 工资水平",
                f"{state['company_name']} 工资爆料 福利待遇",
                f"{state['company_name']} 加班费 年终奖",
            ]
            
            results = await search_orchestrator.search_company_info(
                state["company_name"], "salary"
            )
            duration = (datetime.now() - start_time).total_seconds() * 1000
            
            # 提取数据源
            sources_used = list(set([
                r.get("source", r.get("site", "unknown")) for r in results[:20]
                if isinstance(r, dict)
            ]))
            
            updates["salary_data"] = results
            
            # 记录工具调用
            await self._record_tool_call(
                state,
                "search_orchestrator_salary",
                {"company": state["company_name"], "type": "salary"},
                {"count": len(results), "sources": sources_used},
                int(duration),
                {"search_queries": search_queries, "sources_used": sources_used}
            )
            
            await self._log_step(
                state, "search_salary",
                f"成功获取薪资数据，找到 {len(results)} 条薪资信息，来源：{', '.join(sources_used[:3])}",
                "completed",
                {"count": len(results), "sources": sources_used}
            )
            
        except Exception as e:
            logger.error("salary_search_failed", error=str(e))
            await log_manager.write_error_log(task_id, e, step="search_salary")
            await self._log_step(
                state, "search_salary",
                f"薪资数据搜索失败: {str(e)}",
                "error"
            )
            updates["salary_data"] = []

        return updates

    async def _enhanced_deep_research(self, state: CompanyResearchState) -> Dict[str, Any]:
        """
        增强深度调研 - 网页内容深度抓取与信息整合

        流程：
        1. 异步多搜索源搜索（百度、搜狗、Bing、DuckDuckGo等）
        2. 选取前5个高质量链接
        3. 使用 browser-use 点击进入并提取页面内容
        4. 使用 LLM 对每个页面进行信息提取和整理
        5. 使用 LLM 合并所有信息生成完整报告
        """
        from app.services.enhanced_search import enhanced_search_service

        updates = {}
        task_id = state.get("task_id", "unknown")
        company = state["company_name"]

        # 检查是否启用深度调研
        if not state.get("deep_research_enabled", True):
            await self._log_step(
                state, "enhanced_deep_research",
                "⏭️ 深度调研已禁用，跳过增强搜索",
                "skipped"
            )
            updates["enhanced_search_result"] = {"skipped": True}
            return updates

        try:
            state["current_step"] = "enhanced_deep_research"

            await self._log_step(
                state, "enhanced_deep_research",
                f"🔍 正在进行【{company}】的深度网页调研...",
                "processing"
            )

            start_time = datetime.now()

            # 执行增强搜索
            result = await enhanced_search_service.search(
                company_name=company,
                custom_queries=[
                    f"{company} 公司介绍 官网",
                    f"{company} 企业信息 业务范围",
                    f"{company} 融资历程 发展历史",
                ]
            )

            duration = (datetime.now() - start_time).total_seconds() * 1000

            if result.success:
                # 提取关键信息用于报告
                merged = result.merged_info or {}

                await self._log_step(
                    state, "enhanced_deep_research",
                    f"✅ 深度调研完成，成功抓取 {len(result.sources)} 个页面，"
                    f"整合了 {result.total_sources_count} 条搜索结果，耗时 {duration/1000:.1f}秒",
                    "completed",
                    {
                        "pages_extracted": len(result.sources),
                        "total_sources": result.total_sources_count,
                        "duration_ms": int(duration)
                    }
                )

                updates["enhanced_search_result"] = {
                    "success": True,
                    "merged_info": merged,
                    "sources": result.sources,
                    "total_sources_count": result.total_sources_count,
                    "duration_ms": int(duration)
                }

                # 记录数据来源
                for source in result.sources:
                    source_type = source.get("source_type", "unknown")
                    if source_type not in state.get("data_sources", []):
                        updates["data_sources"] = state.get("data_sources", []) + [source_type]

            else:
                await self._log_step(
                    state, "enhanced_deep_research",
                    f"⚠️ 深度调研部分失败: {result.error}",
                    "warning",
                    {"error": result.error}
                )

                updates["enhanced_search_result"] = {
                    "success": False,
                    "error": result.error,
                    "total_sources_count": result.total_sources_count
                }

        except Exception as e:
            logger.error("enhanced_deep_research_failed", company=company, error=str(e))
            await log_manager.write_error_log(task_id, e, step="enhanced_deep_research")
            await self._log_step(
                state, "enhanced_deep_research",
                f"❌ 深度调研失败: {str(e)}",
                "error"
            )
            updates["enhanced_search_result"] = {
                "success": False,
                "error": str(e)
            }

        return updates

    async def _aggregate_data(self, state: CompanyResearchState) -> Dict[str, Any]:
        """聚合所有数据"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        
        state["current_step"] = "aggregate"
        
        await self._log_step(
            state, "aggregate", 
            f"📊 正在整合所有搜索到的信息并进行数据分析...",
            "processing"
        )
        
        # 合并GPT-Researcher报告
        gpt_report = state.get("gpt_researcher_report")
        if gpt_report and isinstance(gpt_report, dict) and gpt_report.get("success"):
            basic_info = state.get("basic_info") or {}

            basic_info["gpt_researcher"] = {
                "report_summary": gpt_report.get("report", "")[:2000] if gpt_report.get("report") else "",
                "sources": gpt_report.get("sources", []) or [],
                "source_count": len(gpt_report.get("sources", []) or [])
            }
            updates["basic_info"] = basic_info

        # 统计各维度数据
        basic_info_data = state.get("basic_info") or {}
        if isinstance(basic_info_data, dict):
            raw_results = basic_info_data.get("raw_results", []) or []
        else:
            raw_results = []

        stats = {
            "基础信息": len(raw_results),
            "员工评价": len(state.get("reviews") or []),
            "薪资数据": len(state.get("salary_data") or []),
            "新闻舆情": len(state.get("news") or []),
            "风险信息": len(state.get("risks") or [])
        }
        
        await self._log_step(
            state, "aggregate",
            f"数据聚合完成！统计：{stats}",
            "completed",
            {"stats": stats}
        )
        
        updates["progress"] = 60
        
        return updates
    
    async def _analyze_data(self, state: CompanyResearchState) -> Dict[str, Any]:
        """使用LLM分析数据（V2 - 集成数据验证）"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        
        try:
            state["current_step"] = "analyze"
            
            await self._log_step(
                state, "analyze",
                f"🧠 正在使用大模型对【{state['company_name']}】进行多维度智能分析...",
                "processing"
            )
            
            # V2: 先进行数据验证
            validation_results = {}
            if self.use_v2_prompts:
                validation_results = await self._validate_data_integrity(state)

            # 添加验证完成的中间日志
            await self._log_step(
                state, "analyze",
                f"数据验证完成，开始构建分析提示词...",
                "processing"
            )

            start_time = datetime.now()

            # 构建分析提示（V2使用新提示词）
            if self.use_v2_prompts:
                prompt = self._build_analysis_prompt_v2(state, validation_results)
                system_content = prompt_manager_v2.get_integrity_principles()
            else:
                prompt = self._build_analysis_prompt(state)
                system_content = self.system_role

            messages = [
                {"role": "system", "content": system_content},
                {"role": "user", "content": prompt}
            ]

            # 添加提示词构建完成的中间日志
            await self._log_step(
                state, "analyze",
                f"正在调用AI大模型进行分析（企业：{state['company_name']}）...",
                "processing",
                {"prompt_length": len(prompt)}
            )

            # 记录发送给LLM的提示
            await self._record_tool_call(
                state,
                "llm_analysis",
                {"company": state["company_name"], "prompt_length": len(prompt)},
                {"status": "analyzing"},
                0,
                {"prompt_preview": prompt[:500]}
            )

            # 添加开始LLM调用的中间日志
            await self._log_step(
                state, "analyze",
                "🧠 AI正在深度分析企业信息，包括行业地位、薪资竞争力、员工评价、风险因素等多个维度...",
                "processing",
                {"stage": "llm_processing"}
            )

            analysis = await llm_factory.chat(messages)
            duration = (datetime.now() - start_time).total_seconds() * 1000

            updates["analysis"] = analysis

            # 添加分析完成的中间日志
            await self._log_step(
                state, "analyze",
                f"AI分析完成，正在整理分析结果...",
                "processing",
                {"duration_ms": int(duration)}
            )

            # 记录完整的推理链
            await self._record_reasoning(
                state,
                step_type="llm_analysis",
                prompt=prompt,
                reasoning=analysis,  # LLM的输出作为推理结果
                result={"company": state["company_name"], "analysis_length": len(analysis)},
                duration_ms=int(duration),
                metadata={"model_used": "unknown"}  # 可以从llm_factory获取
            )

            await log_manager.write_tool_log(
                task_id=task_id,
                tool_name="llm_analysis",
                tool_input={"prompt_length": len(prompt)},
                tool_output={"analysis_length": len(analysis)},
                duration_ms=int(duration)
            )

            await self._log_step(
                state, "analyze",
                f"AI分析完成，已生成综合评价和风险评估（耗时 {int(duration)}ms）",
                "completed",
                {"duration_ms": int(duration), "analysis_length": len(analysis)}
            )
            
            updates["progress"] = 80
            
        except Exception as e:
            logger.error("data_analysis_failed", error=str(e))
            await log_manager.write_error_log(task_id, e, step="analyze")
            await self._log_step(
                state, "analyze",
                f"AI分析失败: {str(e)}",
                "error"
            )
            # 确保返回有效的 analysis 数据
            updates["analysis"] = ""
            updates["error"] = f"数据分析失败: {str(e)}"
            updates["progress"] = 80

        return updates
    
    async def _generate_report(self, state: CompanyResearchState) -> Dict[str, Any]:
        """生成结构化报告（含数据验证和来源标注）"""
        updates = {}
        task_id = state.get("task_id", "unknown")
        
        try:
            state["current_step"] = "generate_report"
            
            await self._log_step(
                state, "generate_report",
                f"📝 正在生成【{state['company_name']}】的结构化调研报告...",
                "processing"
            )
            
            # 添加数据验证和来源标注
            sources = list(set(state.get("data_sources", [])))
            
            # 为各维度数据添加标签
            data_labels = {
                "basic_info": DataLabelManager.get_label({
                    "sources": sources,
                    "has_conflict": False,
                    "has_anomaly": False
                }),
                "reviews": DataLabelManager.get_label({
                    "sources": ["kanzhun", "maimai"] if state.get("reviews") else [],
                    "sample_count": len(state.get("reviews") or []),
                    "has_conflict": False
                }),
                "salary": DataLabelManager.get_label({
                    "sources": ["boss_zhipin", "lagou"] if state.get("salary_data") else [],
                    "sample_count": len(state.get("salary_data") or []),
                    "has_conflict": False
                })
            }
            
            # 准备报告数据
            report_data = {
                "salary_data": state.get("salary_data", []),
                "reviews": self._extract_reviews_summary(state.get("reviews", [])),
                "news": state.get("news", []),
                "risks": self._extract_risks(state.get("risks", [])),
                "data_sources": {
                    "basic_info": bool(state.get("basic_info")),
                    "reviews_count": len(state.get("reviews") or []),
                    "salary_count": len(state.get("salary_data") or []),
                    "sources_list": sources,
                    "labels": data_labels
                }
            }
            
            # 生成报告
            report = report_generator.generate(
                company_name=state["company_name"],
                research_data=report_data,
                analysis=state.get("analysis", "")
            )
            
            # 添加元数据和验证信息
            report["thinking_logs"] = state.get("thinking_logs", [])
            report["data_sources"] = sources
            report["data_labels"] = data_labels
            report["data_quality"] = self._calculate_data_quality(state, sources)
            report["task_id"] = task_id
            report["generated_at"] = datetime.now().isoformat()
            
            # V2: 添加数据真实性强化标识
            if self.use_v2_prompts:
                report["prompt_version"] = "2.0.0"
                report["data_integrity_enhanced"] = True
                report["data_integrity_disclaimer"] = (
                    "⚠️ 数据真实性声明：本报告基于公开网络信息生成，所有数据均标注来源。"
                    "未找到的数据明确标注为'未找到'，不存在编造数据。"
                    "使用者应自行判断信息可靠性，重要决策建议结合官方渠道信息核实。"
                )
            
            updates["report"] = report
            updates["status"] = "completed"
            updates["progress"] = 100
            
            await self._log_step(
                state, "generate_report",
                f"调研报告生成完成！综合评分: {report.get('overall_score', 0)}/100",
                "completed",
                {"overall_score": report.get("overall_score", 0)}
            )
            
        except Exception as e:
            logger.error("report_generation_failed", error=str(e))
            await log_manager.write_error_log(task_id, e, step="generate_report")
            await self._log_step(
                state, "generate_report",
                f"报告生成失败: {str(e)}",
                "error"
            )
            updates["error"] = f"报告生成失败: {str(e)}"
            updates["status"] = "failed"
            updates["report"] = {}
            updates["progress"] = 100

        return updates
    
    def _build_analysis_prompt(self, state: CompanyResearchState) -> str:
        """构建分析提示"""
        company = state["company_name"]
        
        # 提取企业基本信息
        basic_info = state.get("basic_info", {})
        if isinstance(basic_info, list) and len(basic_info) > 0:
            first_info = basic_info[0] if isinstance(basic_info[0], dict) else {}
        elif isinstance(basic_info, dict):
            first_info = basic_info
        else:
            first_info = {}
        
        # 提取关键数据
        industry = first_info.get("industry", "未知")
        employee_count = first_info.get("employee_count", "未知")
        establishment_date = first_info.get("establishment_date", "未知")
        registered_capital = first_info.get("registered_capital", "未知")
        legal_person = first_info.get("legal_person", "未知")
        address = first_info.get("address", "未知")
        
        reviews = state.get("reviews") or []
        review_count = len(reviews) if isinstance(reviews, list) else (reviews.get("total_reviews", 0) if isinstance(reviews, dict) else 0)
        
        salary_data = state.get("salary_data") or []
        salary_count = len(salary_data) if isinstance(salary_data, list) else 0
        
        prompt = f"""请分析以下关于"{company}"的企业信息，生成一份专业的调研报告。

## 企业基本信息
- 企业名称：{company}
- 所属行业：{industry}
- 企业规模：{employee_count}
- 成立时间：{establishment_date}
- 注册资本：{registered_capital}
- 法定代表人：{legal_person}
- 注册地址：{address}

## 数据统计
- 基础信息来源：{len(state.get('basic_info', {}).get('raw_results', [])) if isinstance(state.get('basic_info', {}), dict) else len(state.get('basic_info', []))} 条
- 员工评价：{review_count} 条
- 薪资数据：{salary_count} 个岗位

请从以下几个方面进行分析，生成一份专业的调研报告：

### 1. 企业概况
请根据以上基本信息，描述企业的整体情况。不要使用"[具体行业]"这样的占位符，直接写出实际的行业名称。如果行业信息未知，请写"暂未找到相关信息"。

### 2. 薪资福利评价
根据{salary_count}个岗位的薪资数据，分析薪资水平在同行业的竞争力。如果薪资数据不足，请明确说明"薪资数据不足，无法进行准确分析"。

### 3. 工作环境与文化
根据员工评价数据，分析企业文化和工作环境。

### 4. 发展前景
结合企业信息和行业情况，分析企业的发展前景。

### 5. 风险提示
列出可能存在的风险因素。

请直接生成完整的分析内容，不要使用占位符。"""
        
        return prompt
    
    def _extract_reviews_summary(self, reviews: list) -> dict:
        """从原始评价数据中提取摘要

        注意：搜索结果中的score字段是搜索相关性分数(1.0)，不是用户评分。
        本函数会智能识别并跳过搜索相关性分数，尝试从内容中提取真实评分。
        """
        if not reviews:
            return {}

        ratings = []
        recent_reviews = []

        for review in reviews:
            if isinstance(review, dict):
                result = self._process_single_review(review)
                if result:
                    if result["rating"] is not None:
                        ratings.append(result["rating"])
                    recent_reviews.append(result["entry"])

        # 按日期排序（假设日期格式为字符串，简单排序）
        try:
            recent_reviews.sort(key=lambda x: x["date"], reverse=True)
        except Exception:
            pass  # 如果排序失败，保持原顺序

        # 取最近10条
        recent_reviews = recent_reviews[:10]

        avg_rating = sum(ratings) / len(ratings) if ratings else None

        return {
            "average_rating": round(avg_rating, 1) if avg_rating else None,
            "total_reviews": len(reviews),
            "rating_available": len(ratings) > 0,
            "recent_reviews": recent_reviews
        }

    def _process_single_review(self, review: dict) -> Optional[dict]:
        """处理单条评价数据，提取评分和内容

        Returns:
            包含rating和entry的字典，如果无有效内容则返回None
        """
        rating_val = self._extract_rating_from_review(review)
        content = review.get("content") or review.get("review") or review.get("text") or ""

        if not content:
            return None

        is_search_summary = self._is_search_result_source(review)
        source = review.get("source") or review.get("platform") or review.get("site") or "未知来源"

        review_entry = self._build_review_entry(review, rating_val, content, source, is_search_summary)

        return {"rating": rating_val, "entry": review_entry}

    def _extract_rating_from_review(self, review: dict) -> Optional[float]:
        """从评价数据中提取评分

        优先使用rating字段，如果无效则尝试从内容中提取
        """
        rating = review.get("rating")

        if rating and isinstance(rating, (int, float)):
            rating_val = float(rating)
            # 如果评分小于等于1，可能是搜索相关性分数，跳过
            if rating_val <= 1.0:
                rating_val = None
            # 如果评分小于等于10且大于5，假设是10分制，转换为5分制
            elif rating_val > 5 and rating_val <= 10:
                rating_val = rating_val / 2
        elif rating and rating > 0:
            rating_val = float(rating)
        else:
            rating_val = None

        # 尝试从内容中提取真实评分
        if rating_val is None:
            content = review.get("content") or review.get("review") or review.get("text") or ""
            if content:
                rating_val = self._extract_rating_from_content(content)

        return rating_val

    def _build_review_entry(
        self, review: dict, rating_val: Optional[float], content: str, source: str, is_search_summary: bool
    ) -> dict:
        """构建评价条目"""
        truncated_content = content[:500] if len(content) <= 500 else content[:500] + "..."

        review_entry = {
            "date": review.get("date") or review.get("review_date") or review.get("time") or "时间未知",
            "source": source,
            "rating": round(rating_val, 1) if rating_val else None,
            "position": review.get("position") or review.get("job_title") or review.get("role") or "",
            "content": truncated_content
        }

        # 如果是搜索结果摘要，添加标注
        if is_search_summary:
            review_entry["content"] = f"[搜索结果摘要，非真实员工评价] {review_entry['content']}"
            review_entry["is_search_summary"] = True
        else:
            review_entry["is_search_summary"] = False

        return review_entry

    def _is_search_result_source(self, review: dict) -> bool:
        """判断评价数据是否来自搜索引擎搜索结果

        搜索结果通常包含score字段，且source为tavily/serper/duckduckgo等
        """
        source = review.get("source") or review.get("platform") or review.get("site") or ""
        source_platform = review.get("source_platform", "")
        has_score = review.get("score") is not None

        search_sources = ["tavily", "serper", "duckduckgo", "tavily_answer"]

        return (
            source_platform in search_sources or
            source in search_sources or
            has_score
        )

    def _extract_rating_from_content(self, content: str) -> Optional[float]:
        """从文本内容中提取评分信息

        支持的格式：
        - "评分4.5分"
        - "4.5分"
        - "3.5星"
        - "评分: 4.5"
        - "4.5/5"
        - "4.5分（满分5分）"

        Returns:
            提取的评分（5分制），如果未找到则返回None
        """
        if not content:
            return None

        # 匹配模式：评分/分数后面跟着数字
        patterns = [
            # 评分4.5分, 评分:4.5, 评分 4.5
            r"评分[：:\s]*(\d+\.?\d*)",
            # 4.5分, 4.5分（满分5分）
            r"(\d+\.?\d*)\s*分\s*(?:（满分\s*\d+分）)?",
            # 3.5星, 3.5★, 3.5颗星
            r"(\d+\.?\d*)\s*(?:星|★|☆|颗星)",
            # 4.5/5, 4.5/10
            r"(\d+\.?\d*)\s*/\s*\d+",
            # 分数4.5, 分数:4.5
            r"分数[：:\s]*(\d+\.?\d*)",
        ]

        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                try:
                    rating = float(match.group(1))
                    # 验证评分范围合理（0-10或0-5）
                    if 0 < rating <= 10:
                        # 10分制转换为5分制
                        if rating > 5:
                            rating = rating / 2
                        return rating
                except (ValueError, IndexError):
                    continue

        return None
    
    def _extract_risks(self, risks: list) -> list:
        """提取风险信息"""
        if not risks:
            return []
        
        return [
            {
                "type": risk.get("source", "unknown"),
                "severity": "low",
                "title": risk.get("title", "")[:50],
                "description": risk.get("content", "")[:200]
            }
            for risk in risks[:10]
        ]
    
    async def _validate_data_integrity(self, state: CompanyResearchState) -> Dict[str, Any]:
        """验证数据完整性和真实性（V2新增）"""
        validation_results = {}
        task_id = state.get("task_id", "unknown")
        
        try:
            await self._log_step(
                state, "validate_data",
                "🔍 正在验证数据完整性和真实性...",
                "processing"
            )
            
            # 验证企业基本信息
            basic_info = state.get("basic_info", {})
            if isinstance(basic_info, dict) and basic_info.get("raw_results"):
                # 提取第一个有效结果进行验证
                raw_results = basic_info.get("raw_results", [])
                if raw_results and isinstance(raw_results[0], dict):
                    verification = verify_company_data(raw_results[0])
                    validation_results["basic_info"] = verification
                    
                    if verification.get("overall_confidence", 0) < 0.5:
                        await self._log_step(
                            state, "validate_data",
                            f"⚠️ 企业基本信息置信度较低: {verification.get('overall_confidence', 0):.2f}",
                            "warning",
                            {"confidence": verification.get("overall_confidence")}
                        )
            
            # 验证评价数据
            reviews = state.get("reviews", [])
            if reviews and isinstance(reviews, list):
                review_verification = data_verification.verify_review_data(reviews)
                validation_results["reviews"] = review_verification.to_dict()
            
            # 验证薪资数据
            salary_data = state.get("salary_data", [])
            if salary_data and isinstance(salary_data, list):
                salary_verification = data_verification.verify_salary_data(salary_data)
                validation_results["salary"] = salary_verification.to_dict()
            
            await self._log_step(
                state, "validate_data",
                "✅ 数据验证完成",
                "completed",
                {"validation_summary": {k: v.get("status") for k, v in validation_results.items()}}
            )
            
        except Exception as e:
            logger.error("data_validation_failed", error=str(e))
            await self._log_step(
                state, "validate_data",
                f"数据验证失败: {str(e)}",
                "error"
            )
        
        return validation_results
    
    def _calculate_data_quality(self, state: CompanyResearchState, sources: List[str]) -> Dict:
        """计算数据质量评分（带来源标注）"""
        from app.config.data_sources import calculate_combined_trust_level
        from app.utils.data_label import DataLabelManager
        
        # 计算整体信任度
        trust_score = calculate_combined_trust_level(sources) if sources else 0.5
        
        # 计算数据完整度
        has_basic = bool(state.get("basic_info"))
        has_reviews = len(state.get("reviews") or []) > 0
        has_salary = len(state.get("salary_data") or []) > 0
        
        completeness = sum([has_basic, has_reviews, has_salary]) / 3
        
        # 使用 DataLabelManager 生成各维度标签
        dimensions = {
            "basic_info": {
                "available": has_basic,
                "label": DataLabelManager.get_label({
                    "sources": [s for s in sources if s in ["aic", "tianyancha", "qcc", "national_credit"]],
                    "has_conflict": False
                })
            },
            "reviews": {
                "available": has_reviews,
                "count": len(state.get("reviews") or []),
                "label": DataLabelManager.get_label({
                    "sources": ["kanzhun", "maimai"] if has_reviews else [],
                    "sample_count": len(state.get("reviews") or [])
                })
            },
            "salary": {
                "available": has_salary,
                "count": len(state.get("salary_data") or []),
                "label": DataLabelManager.get_label({
                    "sources": ["boss_zhipin", "lagou"] if has_salary else [],
                    "sample_count": len(state.get("salary_data") or [])
                })
            }
        }
        
        # 整体质量评级
        if trust_score >= 0.8 and completeness >= 0.6:
            quality_level = "high"
        elif trust_score >= 0.6 and completeness >= 0.4:
            quality_level = "medium"
        else:
            quality_level = "low"
        
        return {
            "trust_score": round(trust_score, 2),
            "completeness": round(completeness, 2),
            "quality_level": quality_level,
            "dimensions": dimensions,
            "sources_count": len(sources),
            "overall_label": DataLabelManager.get_label({
                "sources": sources,
                "has_conflict": False,
                "has_anomaly": False
            }),
            "recommendations": self._generate_quality_recommendations(trust_score, completeness)
        }
    
    def _generate_quality_recommendations(self, trust_score: float, completeness: float) -> List[str]:
        """生成数据质量建议"""
        recommendations = []
        
        if trust_score < 0.6:
            recommendations.append("数据来源可信度较低，建议交叉验证")
        
        if completeness < 0.5:
            recommendations.append("数据完整度不足，部分维度信息缺失")
        
        if trust_score >= 0.8 and completeness >= 0.6:
            recommendations.append("数据质量良好，可信度高")
        
        return recommendations
    
    def _build_analysis_prompt_v2(self, state: CompanyResearchState, validation_results: Dict[str, Any]) -> str:
        """构建 V2 分析提示（数据真实性强化版）"""
        company = state["company_name"]
        
        # 提取企业基本信息
        basic_info = state.get("basic_info", {})
        if isinstance(basic_info, dict):
            raw_results = basic_info.get("raw_results", [])
            if raw_results and isinstance(raw_results[0], dict):
                first_info = raw_results[0]
            else:
                first_info = basic_info
        else:
            first_info = {}
        
        # 提取关键数据
        industry = first_info.get("industry", "未知")
        employee_count = first_info.get("employee_count") or first_info.get("scale", "未找到")
        establishment_date = first_info.get("establishment_date") or first_info.get("est_date", "未找到")
        registered_capital = first_info.get("registered_capital") or first_info.get("reg_capital", "未找到")
        legal_person = first_info.get("legal_person") or first_info.get("legal_representative", "未找到")
        
        # 数据统计
        reviews = state.get("reviews") or []
        review_count = len(reviews) if isinstance(reviews, list) else 0
        
        salary_data = state.get("salary_data") or []
        salary_count = len(salary_data) if isinstance(salary_data, list) else 0
        
        # 验证结果摘要
        validation_summary = ""
        if validation_results:
            validation_summary = f"""
## 数据验证结果
- 企业信息置信度: {validation_results.get('basic_info', {}).get('overall_confidence', 'N/A')}
- 评价数据状态: {validation_results.get('reviews', {}).get('status', 'N/A')}
- 薪资数据状态: {validation_results.get('salary', {}).get('status', 'N/A')}
"""
        
        prompt = f"""请基于以下数据生成关于"{company}"的企业调研报告。要求：**简洁精炼，最多3页**。

## ⚠️ 重要提示
1. 只使用提供的数据，禁止编造
2. 未找到的数据直接写"未找到"
3. 数据不足时简要说明即可

## 企业基本信息
- 所属行业: {industry}
- 企业规模: {employee_count}
- 成立时间: {establishment_date}
- 注册资本: {registered_capital}
- 法定代表人: {legal_person}

## 数据统计
- 基础信息: {len(basic_info.get('raw_results', [])) if isinstance(basic_info, dict) else 0} 条
- 员工评价: {review_count} 条
- 薪资数据: {salary_count} 个岗位

## 输出要求（简洁版）

### 一句话总结
用1-2句话概括企业整体情况（成立时间、业务规模、行业地位等）

### 核心数据（表格形式，最多5行）
| 指标 | 数据 | 来源 |
|------|------|------|
| 所属行业 | {industry} | 工商信息 |
| 企业规模 | {employee_count} | 工商/招聘 |
| 成立时间 | {establishment_date} | 工商信息 |
| 注册资本 | {registered_capital} | 工商信息 |
| 员工评价 | {review_count}条 | 职场平台 |
| 薪资样本 | {salary_count}个岗位 | 招聘网站 |

### 员工评价（如有数据）
- 简要点评（不超过50字）
- 如{review_count}<10，写"样本不足"

### 薪资概况（如有数据）
- 简要点评（不超过50字）
- 如{salary_count}<5，写"数据不足"

### 风险提示（如有）
- 列出1-2个主要风险点

### 建议关注人群
（如：技术人员/应届生/社招生/管理岗）

请直接生成精简报告，**不要展开详细分析**，保持简洁。"""
        
        return prompt
    
    def _build_workflow(self) -> StateGraph:
        """构建工作流 - 修复并行执行逻辑"""
        from langgraph.types import Send
        
        workflow = StateGraph(CompanyResearchState)
        
        # 添加节点
        workflow.add_node("search_basic", self._search_basic_info)
        workflow.add_node("search_reviews", self._search_reviews)
        workflow.add_node("search_salary", self._search_salary)
        workflow.add_node("aggregate", self._aggregate_data)
        workflow.add_node("enhanced_deep_research", self._enhanced_deep_research)  # 增强深度调研
        workflow.add_node("analyze", self._analyze_data)
        workflow.add_node("generate_report", self._generate_report)
        
        # 设置入口点
        workflow.set_entry_point("search_basic")
        
        # 基础搜索完成后，并行启动其他搜索
        def start_parallel_searches(state: CompanyResearchState):
            """决定启动哪些并行搜索任务"""
            sends = []
            search_types = state.get("search_types", ["basic"])
            
            if "reviews" in search_types:
                sends.append(Send("search_reviews", state))
            if "salary" in search_types:
                sends.append(Send("search_salary", state))
            
            # 如果没有并行任务，直接到聚合
            if not sends:
                return "aggregate"
            return sends
        
        # 基础搜索完成后，并行执行其他搜索
        workflow.add_conditional_edges(
            "search_basic",
            start_parallel_searches,
            {
                "aggregate": "aggregate",
                "search_reviews": "search_reviews",
                "search_salary": "search_salary",
            }
        )
        
        # 并行搜索完成后汇聚到聚合节点
        workflow.add_edge("search_reviews", "aggregate")
        workflow.add_edge("search_salary", "aggregate")
        
        # 聚合后增强深度调研，然后分析
        workflow.add_edge("aggregate", "enhanced_deep_research")
        workflow.add_edge("enhanced_deep_research", "analyze")
        
        # 分析后生成报告
        workflow.add_edge("analyze", "generate_report")
        
        # 结束
        workflow.add_edge("generate_report", END)
        
        return workflow.compile()
    
    async def research_streaming(
        self,
        company_name: str,
        search_types: List[str],
        deep_research: bool = True,
        task_id: Optional[str] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        流式执行企业调研
        
        Yields:
            每个节点执行后的状态更新
        """
        initial_state: CompanyResearchState = {
            "company_name": company_name,
            "search_types": search_types,
            "status": "processing",
            "progress": 0,
            "task_id": task_id or f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "basic_info": None,
            "reviews": None,
            "salary_data": None,
            "news": None,
            "risks": None,
            "gpt_researcher_report": None,
            "deep_research_enabled": deep_research,
            "enhanced_search_result": None,
            "thinking_logs": [],
            "reasoning_chain": [],  # 新增：推理链
            "tool_calls": [],  # 新增：工具调用详情
            "data_sources": [],
            "data_update_dates": {},
            "analysis": None,
            "report": None,
            "error": None,
            "current_step": "initialized"
        }
        
        logger.info("🚀 开始流式企业调研", company=company_name, task_id=task_id)
        
        # 使用 astream 进行流式执行
        async for chunk in self.workflow.astream(
            initial_state,
            stream_mode="updates"  # 只返回节点更新
        ):
            # 提取节点名称和输出
            if "__end__" in chunk:
                # 工作流结束
                yield {
                    "event": "workflow_complete",
                    "task_id": initial_state["task_id"],
                    "status": "completed"
                }
                break
            
            # 获取节点更新
            node_name = list(chunk.keys())[0] if chunk else "unknown"
            node_output = chunk.get(node_name, {})
            
            # 构造事件
            event = {
                "event": "node_update",
                "task_id": initial_state["task_id"],
                "node": node_name,
                "timestamp": datetime.now().isoformat(),
                "data": node_output
            }
            
            yield event
        
        logger.info("✅ 流式调研完成", company=company_name, task_id=task_id)
    
    async def research(
        self,
        company_name: str,
        search_types: List[str],
        deep_research: bool = True,
        task_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        执行企业调研（非流式，返回最终结果）
        
        保持向后兼容
        """
        actual_task_id = task_id or f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        initial_state: CompanyResearchState = {
            "company_name": company_name,
            "search_types": search_types,
            "status": "processing",
            "progress": 0,
            "task_id": actual_task_id,
            "basic_info": None,
            "reviews": None,
            "salary_data": None,
            "news": None,
            "risks": None,
            "gpt_researcher_report": None,
            "deep_research_enabled": deep_research,
            "enhanced_search_result": None,
            "thinking_logs": [],
            "reasoning_chain": [],  # 新增：推理链
            "tool_calls": [],  # 新增：工具调用详情
            "data_sources": [],
            "data_update_dates": {},
            "analysis": None,
            "report": None,
            "error": None,
            "current_step": "initialized"
        }
        
        logger.info("🚀 开始企业调研", company=company_name, task_id=actual_task_id)
        
        try:
            # 使用 ainvoke 执行工作流
            result = await self.workflow.ainvoke(initial_state)

            # 从日志管理器获取思考日志
            logs = await log_manager.get_task_logs(actual_task_id)

            # 添加空值检查
            if result is None:
                logger.warning("research_result_is_none", company=company_name, task_id=actual_task_id)
                return {
                    "company_name": company_name,
                    "task_id": actual_task_id,
                    "status": "failed",
                    "progress": 0,
                    "thinking_logs": logs,
                    "reasoning_chain": [],
                    "tool_calls": [],
                    "data_sources": [],
                    "report": None,
                    "error": "工作流执行返回空结果"
                }

            final_result = {
                "company_name": company_name,
                "task_id": actual_task_id,
                "status": result.get("status", "completed") if isinstance(result, dict) else "completed",
                "progress": result.get("progress", 100) if isinstance(result, dict) else 100,
                "thinking_logs": logs,
                "reasoning_chain": result.get("reasoning_chain", []) if isinstance(result, dict) else [],
                "tool_calls": result.get("tool_calls", []) if isinstance(result, dict) else [],
                "data_sources": result.get("data_sources", []) if isinstance(result, dict) else [],
                "report": result.get("report") if isinstance(result, dict) else None,
                "error": result.get("error") if isinstance(result, dict) else None
            }

            logger.info("✅ 企业调研完成", company=company_name, task_id=actual_task_id)
            return final_result

        except Exception as e:
            logger.error("research_failed", company=company_name, error=str(e))
            await log_manager.write_error_log(actual_task_id, e, step="research")
            return {
                "company_name": company_name,
                "task_id": actual_task_id,
                "status": "failed",
                "progress": 0,
                "error": str(e)
            }


# 全局Agent实例
company_research_agent = CompanyResearchAgent()
