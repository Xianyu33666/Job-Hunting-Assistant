import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, BackgroundTasks, HTTPException, status, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agents.company_research import company_research_agent
from app.core.logging import get_logger
from app.models.schemas import (
    CompanySearchRequest as SchemasCompanySearchRequest,
    TaskResponse,
    SearchResult,
    CompanyFuzzySearchResponse,
    CompanySearchSourceStatus,
    CompanyBriefInfo,
)
from app.services.sse_manager import sse_manager
from app.services.company_search import (
    get_company_search_service,
    search_companies,
)
from app.services.search_session import search_session_manager
from app.models.schemas import (
    SearchSessionCreate,
    SearchSessionResponse,
    SearchSessionCompany,
    ResearchHistoryItem,
    SessionResearchRequest,
)

logger = get_logger(__name__)

router = APIRouter()

# 任务存储（内存）
task_store: dict = {}
task_store_lock = asyncio.Lock()

# 导出报告格式
ALLOWED_EXPORT_FORMATS = {"pdf", "word", "docx", "markdown", "md", "json"}


class CompanySearchRequest(SchemasCompanySearchRequest):
    """企业搜索请求（继承并扩展 schema 定义）"""
    # 添加 API 特有的默认值
    search_types: Optional[List[str]] = Field(default=None, description="搜索类型列表")
    include_reviews: bool = Field(default=True, description="是否包含评价")
    include_salary: bool = Field(default=True, description="是否包含薪资")
    include_news: bool = Field(default=True, description="是否包含新闻")
    include_risks: bool = Field(default=True, description="是否包含风险")


@router.post("/company/search", response_model=TaskResponse)
async def search_company(request: CompanySearchRequest, background_tasks: BackgroundTasks):
    """
    创建企业搜索任务
    
    该接口会异步执行企业信息搜索，返回任务ID用于后续查询结果
    """
    logger.info("company_search_requested", company_name=request.company_name)
    
    # 构建搜索类型列表
    search_types = ["basic"]
    if request.include_reviews:
        search_types.append("reviews")
    if request.include_salary:
        search_types.append("salary")
    if request.include_news:
        search_types.append("news")
    if request.include_risks:
        search_types.append("risks")
    
    # 启动调研任务
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    
    # 存储任务初始状态（使用锁保护）
    async with task_store_lock:
        task_store[task_id] = {
            "company_name": request.company_name,
            "search_types": search_types,
            "status": "processing",
            "progress": 0,
            "result": None,
            "gpt_researcher_used": False,
        }
    # 使用 BackgroundTasks 来执行后台任务
    background_tasks.add_task(
        _execute_research, 
        task_id, 
        request.company_name, 
        search_types, 
        request.deep_research
    )
    
    return TaskResponse(
        task_id=task_id,
        status="processing",
        message="企业调研任务已创建，请使用任务ID查询结果",
        estimated_seconds=30,
    )


async def _execute_research(task_id: str, company_name: str, search_types: List[str], deep_research: bool = True):
    """执行调研任务（后台）"""
    logger.info("starting_research_task", task_id=task_id, company_name=company_name)
    try:
        # 传递task_id给agent，以便通过SSE发送思考链和工具调用
        result = await company_research_agent.research(company_name, search_types, deep_research, task_id=task_id)
        async with task_store_lock:
            if task_id in task_store:
                # 添加空值检查
                if result and isinstance(result, dict):
                    task_store[task_id]["status"] = result.get("status", "failed")
                    task_store[task_id]["progress"] = result.get("progress", 0)
                    task_store[task_id]["result"] = result.get("report")
                    task_store[task_id]["error"] = result.get("error")
                    task_store[task_id]["gpt_researcher_used"] = result.get("gpt_researcher_used", False)
                    # 保存思考日志到任务存储（从 result 或 report 中获取）
                    thinking_logs = result.get("thinking_logs", [])
                    if not thinking_logs and result.get("report"):
                        thinking_logs = result["report"].get("thinking_logs", []) if isinstance(result.get("report"), dict) else []
                    task_store[task_id]["thinking_logs"] = thinking_logs
                    # 保存数据来源
                    task_store[task_id]["data_sources"] = result.get("data_sources", [])
                else:
                    task_store[task_id]["status"] = "failed"
                    task_store[task_id]["progress"] = 0
                    task_store[task_id]["error"] = "调研返回结果为空"
    except Exception as e:
        logger.error("research_task_failed", task_id=task_id, error=str(e))
        async with task_store_lock:
            if task_id in task_store:
                task_store[task_id]["status"] = "failed"
                task_store[task_id]["error"] = str(e)
                task_store[task_id]["progress"] = 0


@router.get("/company/search/{task_id}", response_model=SearchResult)
async def get_search_result(task_id: str):
    """
    获取企业搜索结果
    
    根据任务ID查询调研进度和结果
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        # 复制任务数据，避免在锁外访问共享数据
        task = dict(task_store[task_id])
    
    # 构建响应
    result = SearchResult(
        task_id=task_id,
        status=task["status"],
        progress=task["progress"],
        deep_research_used=task.get("gpt_researcher_used", False),
    )
    
    # 如果任务完成，填充详细结果
    if task["status"] == "completed" and task.get("result"):
        report = task["result"]
        result.company_info = report.get("company_name")
        result.report = report  # 填充完整报告
    
    # 如果任务失败，填充错误信息
    if task["status"] == "failed":
        result.error_message = task.get("error", "未知错误")
    
    return result


@router.get("/company/search/{task_id}/thinking")
async def get_thinking_logs(task_id: str):
    """
    获取思考日志
    
    返回AI Agent的推理过程和中间状态
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        task = dict(task_store[task_id])
    
    # 获取报告（如果有）
    report = task.get("result")
    
    # 优先从task获取思考日志
    thinking_logs = task.get("thinking_logs", [])
    
    # 如果思考日志为空但任务正在进行，返回一个等待消息
    if not thinking_logs and task.get("status") == "processing":
        thinking_logs = [{
            "timestamp": "",
            "step": "初始化",
            "details": "正在启动调研引擎，请稍候...",
            "status": "processing"
        }]
    
    return {
        "task_id": task_id,
        "company_name": task.get("company_name"),
        "status": task.get("status"),
        "thinking_logs": thinking_logs,
        "data_sources": (report.get("data_sources", []) if report else []) or task.get("data_sources", []),
        "current_progress": task.get("progress", 0),
        "error": task.get("error")
    }


@router.get("/company/search/{task_id}/export-options")
async def get_export_options(task_id: str):
    """
    获取报告导出选项
    
    在报告生成完成后，提示用户可以选择的导出格式
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        # 复制数据避免在锁外访问共享资源
        task = dict(task_store[task_id])
    
    if task.get("status") != "completed":
        return {
            "task_id": task_id,
            "status": task.get("status"),
            "message": "报告尚未生成完成，请稍后再试",
            "progress": task.get("progress", 0),
            "available": False
        }
    
    return {
        "task_id": task_id,
        "status": "completed",
        "message": "调研报告已完成！您可以选择以下操作：",
        "available": True,
        "export_options": [
            {
                "format": "pdf",
                "name": "PDF文档",
                "description": "适合打印和正式场合使用",
                "endpoint": f"/api/v1/report/download/{task_id}?format=pdf"
            },
            {
                "format": "markdown",
                "name": "Markdown",
                "description": "适合分享和编辑",
                "endpoint": f"/api/v1/report/download/{task_id}?format=markdown"
            },
            {
                "format": "json",
                "name": "JSON数据",
                "description": "适合程序处理",
                "endpoint": f"/api/v1/report/download/{task_id}?format=json"
            }
        ]
    }


@router.get("/company/search/{task_id}/sources")
async def get_data_sources(task_id: str):
    """
    获取数据来源
    
    返回调研过程中使用的数据源信息
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        task = dict(task_store[task_id])
    
    report = task.get("result")
    
    if not report:
        return {
            "task_id": task_id,
            "status": task.get("status"),
            "message": "暂无数据来源信息",
            "sources": []
        }
    
    # 从报告中提取数据来源
    sources = report.get("data_sources", [])
    
    return {
        "task_id": task_id,
        "status": task.get("status"),
        "message": f"共找到 {len(sources)} 个数据来源",
        "sources": sources
    }


@router.post("/company/search/{task_id}/retry")
async def retry_task(task_id: str):
    """
    重试失败的任务
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        task = dict(task_store[task_id])
    
    # 只有失败的任务才能重试
    if task.get("status") != "failed":
        return {
            "task_id": task_id,
            "status": task.get("status"),
            "message": "只有失败的任务才能重试",
            "success": False
        }
    
    # 获取原始请求参数
    company_name = task.get("company_name")
    search_types = task.get("search_types", ["basic"])
    
    # 更新任务状态
    async with task_store_lock:
        task_store[task_id]["status"] = "processing"
        task_store[task_id]["progress"] = 0
        task_store[task_id]["error"] = None
    
    # 重新执行任务
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    task = loop.create_task(
        _execute_research(task_id, company_name, search_types, False)
    )
    
    return {
        "task_id": task_id,
        "status": "processing",
        "message": "任务已重新开始执行",
        "success": True
    }


@router.delete("/company/search/{task_id}")
async def delete_task(task_id: str):
    """
    删除任务
    """
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        del task_store[task_id]
    
    return {
        "task_id": task_id,
        "message": "任务已删除",
        "success": True
    }


@router.get("/companies/search")
async def quick_search(q: str, limit: int = 5):
    """
    快速搜索企业（同步返回结果）
    
    用于 autocomplete 等场景，返回匹配的热门企业
    """
    # 模拟企业数据（实际应该从数据库查询）
    companies = [
        {"name": "字节跳动", "industry": "互联网", "employees": "10000+"},
        {"name": "阿里巴巴", "industry": "电商", "employees": "10000+"},
        {"name": "腾讯", "industry": "互联网", "employees": "10000+"},
        {"name": "百度", "industry": "互联网", "employees": "5000-10000"},
        {"name": "美团", "industry": "本地生活", "employees": "10000+"},
        {"name": "京东", "industry": "电商", "employees": "10000+"},
        {"name": "拼多多", "industry": "电商", "employees": "5000-10000"},
        {"name": "网易", "industry": "互联网", "employees": "5000-10000"},
        {"name": "滴滴出行", "industry": "出行", "employees": "5000-10000"},
        {"name": "快手", "industry": "短视频", "employees": "5000-10000"},
    ]
    
    # 过滤匹配的企业
    if q:
        q_lower = q.lower()
        companies = [c for c in companies if q_lower in c["name"].lower()]
    
    return {
        "query": q,
        "results": companies[:limit],
        "total": len(companies[:limit])
    }


# 用于引用 background_tasks
background_tasks_ref: dict = {}


@router.get("/company/search/{task_id}/stream")
async def stream_search_progress(task_id: str):
    """
    SSE流式获取调研进度和推理过程
    
    返回事件流:
    - start: 开始调研
    - thinking: AI思考步骤
    - tool_call: 工具调用记录
    - progress: 进度更新
    - partial_result: 中间结果
    - complete: 完成
    - error: 错误
    """
    async def event_generator():
        queue = await sse_manager.connect(task_id)
        try:
            while True:
                try:
                    # 等待事件，设置超时
                    event = await asyncio.wait_for(queue.get(), timeout=60.0)
                    
                    # 格式化为SSE格式
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    
                    # 如果是完成或错误事件，结束流
                    if event.get("type") in ["complete", "error", "close"]:
                        break
                        
                except asyncio.TimeoutError:
                    # 发送心跳保持连接
                    yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': datetime.now().isoformat()})}\n\n"
                    
        except asyncio.CancelledError:
            logger.info("sse_client_cancelled", task_id=task_id)
        except Exception as e:
            logger.error("sse_error", task_id=task_id, error=str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': '连接异常', 'details': str(e)})}\n\n"
        finally:
            await sse_manager.disconnect(task_id)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用Nginx缓冲
            "Access-Control-Allow-Origin": "*",  # CORS支持
            "Access-Control-Allow-Headers": "Cache-Control",
        }
    )


@router.post("/company/search/streaming")
async def create_streaming_search_task(request: CompanySearchRequest):
    """
    创建流式企业搜索任务
    
    返回任务ID，客户端应立即连接到 /company/search/{task_id}/stream 接收实时事件
    """
    logger.info("streaming_search_requested", company_name=request.company_name)
    
    # 构建搜索类型列表
    search_types = ["basic"]
    if request.include_reviews:
        search_types.append("reviews")
    if request.include_salary:
        search_types.append("salary")
    if request.include_news:
        search_types.append("news")
    if request.include_risks:
        search_types.append("risks")
    
    # 生成任务ID
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    
    # 存储任务初始状态
    async with task_store_lock:
        task_store[task_id] = {
            "company_name": request.company_name,
            "search_types": search_types,
            "status": "processing",
            "progress": 0,
            "result": None,
            "gpt_researcher_used": False,
        }
    
    # 启动流式调研任务
    asyncio.create_task(
        _execute_streaming_research(
            task_id, 
            request.company_name, 
            search_types, 
            request.deep_research
        )
    )
    
    return TaskResponse(
        task_id=task_id,
        status="processing",
        message="流式调研任务已创建，请立即连接SSE端点接收实时事件",
        estimated_seconds=30,
    )


async def _execute_streaming_research(
    task_id: str, 
    company_name: str, 
    search_types: List[str], 
    deep_research: bool = True
):
    """执行流式调研任务，通过SSE推送事件"""
    logger.info("starting_streaming_research", task_id=task_id, company_name=company_name)
    
    try:
        # 发送开始事件
        await sse_manager.broadcast_start(
            task_id=task_id,
            company=company_name,
            search_types=search_types,
            message=f"开始调研企业：{company_name}"
        )
        
        # 使用流式Agent执行调研
        final_result = None
        async for event in company_research_agent.research_streaming(
            company_name=company_name,
            search_types=search_types,
            deep_research=deep_research,
            task_id=task_id
        ):
            event_type = event.get("event")
            node_name = event.get("node", "unknown")
            data = event.get("data", {})
            
            # 转换LangGraph事件为SSE事件
            if event_type == "node_update":
                # 节点执行更新
                step_name = _get_step_display_name(node_name)
                progress = _get_step_progress(node_name)
                
                # 发送思考事件
                await sse_manager.broadcast_thinking(
                    task_id=task_id,
                    step=step_name,
                    message=f"正在执行：{step_name}",
                    progress=progress,
                    metadata={"node": node_name}
                )
                
                # 如果有工具调用信息，发送工具调用事件
                if "tool_calls" in data:
                    for tool_call in data["tool_calls"]:
                        await sse_manager.broadcast_tool_call(
                            task_id=task_id,
                            tool=tool_call.get("tool_name", "unknown"),
                            tool_input=tool_call.get("input", {}),
                            output_summary=tool_call.get("output_summary", ""),
                            duration_ms=tool_call.get("duration_ms", 0),
                            metadata=tool_call.get("metadata", {})
                        )
                
                # 发送数据进度事件
                if "basic_info" in data and data["basic_info"]:
                    info = data["basic_info"]
                    count = info.get("source_count", 0)
                    await sse_manager.broadcast_progress(
                        task_id=task_id,
                        category="企业信息",
                        count=count,
                        total=max(count, 10),
                        details=f"已收集 {count} 条企业信息"
                    )
                
                if "reviews" in data and data["reviews"]:
                    reviews = data["reviews"]
                    count = len(reviews) if isinstance(reviews, list) else 0
                    await sse_manager.broadcast_progress(
                        task_id=task_id,
                        category="员工评价",
                        count=count,
                        total=max(count, 10),
                        details=f"已收集 {count} 条员工评价"
                    )
                
                if "salary_data" in data and data["salary_data"]:
                    salaries = data["salary_data"]
                    count = len(salaries) if isinstance(salaries, list) else 0
                    await sse_manager.broadcast_progress(
                        task_id=task_id,
                        category="薪资数据",
                        count=count,
                        total=max(count, 10),
                        details=f"已收集 {count} 条薪资数据"
                    )
                
                # 发送中间结果
                if "analysis" in data and data["analysis"]:
                    await sse_manager.broadcast_partial_result(
                        task_id=task_id,
                        category="AI分析",
                        data={"analysis_preview": data["analysis"][:500]},
                        metadata={"analysis_length": len(data["analysis"])}
                    )
                
                # 更新任务状态
                async with task_store_lock:
                    if task_id in task_store:
                        task_store[task_id]["progress"] = progress
                        # 保存节点输出
                        for key, value in data.items():
                            if key not in task_store[task_id]:
                                task_store[task_id][key] = value
            
            elif event_type == "workflow_complete":
                # 工作流完成
                pass
        
        # 获取最终结果
        # 由于流式执行不返回最终结果，我们需要重新执行一次获取完整结果
        # 或者从task_store中组装结果
        async with task_store_lock:
            if task_id in task_store:
                task_data = task_store[task_id]
                final_result = {
                    "company_name": company_name,
                    "task_id": task_id,
                    "status": task_data.get("status", "completed"),
                    "report": task_data.get("result"),
                    "data_sources": task_data.get("data_sources", [])
                }
        
        # 如果没有最终结果，尝试使用非流式方式获取
        if not final_result or not final_result.get("report"):
            final_result = await company_research_agent.research(
                company_name=company_name,
                search_types=search_types,
                deep_research=deep_research,
                task_id=task_id
            )
            
            # 更新任务存储
            async with task_store_lock:
                if task_id in task_store:
                    task_store[task_id]["status"] = final_result.get("status", "completed")
                    task_store[task_id]["progress"] = final_result.get("progress", 100)
                    task_store[task_id]["result"] = final_result.get("report")
                    task_store[task_id]["thinking_logs"] = final_result.get("thinking_logs", [])
                    task_store[task_id]["data_sources"] = final_result.get("data_sources", [])
        
        # 发送完成事件
        await sse_manager.broadcast_complete(
            task_id=task_id,
            result={
                "task_id": task_id,
                "company_name": company_name,
                "status": final_result.get("status", "completed"),
                "overall_score": final_result.get("report", {}).get("overall_score", 0) if final_result.get("report") else 0,
            },
            message=f"{company_name} 调研完成"
        )
        
        logger.info("streaming_research_completed", task_id=task_id)
        
    except Exception as e:
        logger.error("streaming_research_failed", task_id=task_id, error=str(e))
        
        # 更新任务状态为失败
        async with task_store_lock:
            if task_id in task_store:
                task_store[task_id]["status"] = "failed"
                task_store[task_id]["error"] = str(e)
        
        # 发送错误事件
        await sse_manager.broadcast_error(
            task_id=task_id,
            message=f"调研失败: {str(e)}",
            error_code="RESEARCH_FAILED",
            details={"exception": str(e)}
        )


def _get_step_display_name(node_name: str) -> str:
    """获取步骤显示名称"""
    name_map = {
        "search_basic": "搜索企业基本信息",
        "search_reviews": "搜索员工评价",
        "search_salary": "搜索薪资数据",
        "aggregate": "整合数据",
        "analyze": "AI智能分析",
        "generate_report": "生成调研报告",
    }
    return name_map.get(node_name, node_name)


def _get_step_progress(node_name: str) -> int:
    """获取步骤对应的进度百分比"""
    progress_map = {
        "search_basic": 10,
        "search_reviews": 25,
        "search_salary": 40,
        "aggregate": 60,
        "analyze": 80,
        "generate_report": 100,
    }
    return progress_map.get(node_name, 0)


@router.get("/report/download/{task_id}")
async def download_report(task_id: str, format: str = "markdown"):
    """
    下载调研报告

    支持格式: pdf, markdown, json
    """
    from fastapi.responses import FileResponse, PlainTextResponse
    from urllib.parse import quote
    import json
    import tempfile
    from pathlib import Path
    
    async with task_store_lock:
        if task_id not in task_store:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        task = dict(task_store[task_id])
    
    if task.get("status") != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="报告尚未生成完成"
        )
    
    report = task.get("result", {})
    company_name = report.get("company_name", "unknown")
    
    # 清理文件名
    safe_name = "".join(c for c in company_name if c.isalnum() or c in (' ', '-', '_')).strip()
    
    try:
        if format.lower() in ("markdown", "md"):
            # 返回 Markdown 内容
            content = report.get("content", "")
            if not content:
                # 生成简单的 markdown
                content = f"# {company_name} 调研报告\n\n"
                content += f"**综合评分**: {report.get('overall_score', 0)}/100\n\n"

                # 格式化 data_summary
                data_summary = report.get("data_summary", {})
                if data_summary:
                    content += "## 数据摘要\n\n"
                    if isinstance(data_summary, dict):
                        for key, value in data_summary.items():
                            if isinstance(value, dict):
                                content += f"### {key}\n\n"
                                for k, v in value.items():
                                    content += f"- **{k}**: {v}\n"
                                content += "\n"
                            elif isinstance(value, list):
                                content += f"### {key}\n\n"
                                for item in value:
                                    content += f"- {item}\n"
                                content += "\n"
                            else:
                                content += f"- **{key}**: {value}\n"
                    else:
                        content += f"{data_summary}\n"

                # 添加其他关键信息
                if report.get("pros"):
                    content += "## 优势\n\n"
                    for pro in report.get("pros", []):
                        content += f"- {pro}\n"
                    content += "\n"

                if report.get("cons"):
                    content += "## 风险/问题\n\n"
                    for con in report.get("cons", []):
                        content += f"- {con}\n"
                    content += "\n"

            # 使用 RFC 5987 格式编码中文文件名
            filename_ascii = quote(f"{safe_name}_report.md")
            return PlainTextResponse(
                content=content,
                media_type="text/markdown",
                headers={
                    "Content-Disposition": f"attachment; filename={filename_ascii}; filename*=UTF-8''{quote(safe_name)}_report.md"
                }
            )

        elif format.lower() == "json":
            # 使用 RFC 5987 格式编码中文文件名
            filename_ascii = quote(f"{safe_name}_report.json")
            # 返回 JSON 格式
            return PlainTextResponse(
                content=json.dumps(report, ensure_ascii=False, indent=2),
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename={filename_ascii}; filename*=UTF-8''{quote(safe_name)}_report.json"
                }
            )
        
        elif format.lower() in ("pdf", "word", "docx"):
            # 使用报告生成器导出
            from app.services.report.generator import report_generator

            # 尝试导出
            export_result = report_generator.export_report(
                report=report,
                format=format.lower()
            )

            # 如果导出失败，尝试fallback到markdown
            if not export_result.get("success"):
                error_msg = export_result.get("error", "")

                # 如果是PDF导出失败，提供详细的错误信息和fallback选项
                if format.lower() == "pdf":
                    logger.warning(
                        "pdf_export_failed_using_fallback",
                        company=company_name,
                        error=error_msg
                    )

                    # 返回markdown格式作为fallback
                    content = report.get("content", "")
                    if not content:
                        # 生成简单的markdown
                        content = f"# {company_name} 调研报告\n\n"
                        content += f"**综合评分**: {report.get('overall_score', 0)}/100\n\n"

                        data_summary = report.get("data_summary", {})
                        if data_summary:
                            content += "## 数据摘要\n\n"
                            if isinstance(data_summary, dict):
                                for key, value in data_summary.items():
                                    if isinstance(value, dict):
                                        content += f"### {key}\n\n"
                                        for k, v in value.items():
                                            content += f"- **{k}**: {v}\n"
                                        content += "\n"
                                    elif isinstance(value, list):
                                        content += f"### {key}\n\n"
                                        for item in value:
                                            content += f"- {item}\n"
                                        content += "\n"
                                    else:
                                        content += f"- **{key}**: {value}\n"

                        if report.get("pros"):
                            content += "## 优势\n\n"
                            for pro in report.get("pros", []):
                                content += f"- {pro}\n"
                            content += "\n"

                        if report.get("cons"):
                            content += "## 风险/问题\n\n"
                            for con in report.get("cons", []):
                                content += f"- {con}\n"
                            content += "\n"

                    # 返回markdown格式（PDF导出失败时的fallback）
                    # 使用 RFC 5987 格式编码中文文件名
                    filename_ascii = quote(f"{safe_name}_report.md")
                    return PlainTextResponse(
                        content=content,
                        media_type="text/markdown",
                        headers={
                            "Content-Disposition": f"attachment; filename={filename_ascii}; filename*=UTF-8''{quote(safe_name)}_report.md"
                        }
                    )
                else:
                    # 其他格式失败则抛出错误
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"导出失败: {error_msg}"
                    )

            file_path = export_result.get("file_path")
            file_name = export_result.get("file_name", f"{safe_name}_report.{format.lower()}")

            # 确定 MIME 类型
            mime_types = {
                "pdf": "application/pdf",
                "word": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            }

            return FileResponse(
                path=file_path,
                filename=file_name,
                media_type=mime_types.get(format.lower(), "application/octet-stream")
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的格式: {format}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"report_download_failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载报告失败: {str(e)}"
        )


# ==================== 企业模糊搜索端点 ====================

@router.get("/companies/fuzzy-search", response_model=CompanyFuzzySearchResponse)
async def fuzzy_search_companies(
    keyword: str = Query(..., min_length=2, max_length=100, description="搜索关键词，至少2个字符"),
    limit: int = Query(10, ge=1, le=50, description="返回结果数量，默认10，最大50")
):
    """
    企业模糊搜索
    
    集成多个数据源（爱企查、天眼查、企查查、网页搜索）进行企业模糊匹配搜索，
    返回匹配的企业列表，包含基本信息如统一社会信用代码、法定代表人、注册资本等。
    
    支持自动缓存（30分钟），避免重复请求。
    
    **示例:**
    - `/api/v1/companies/fuzzy-search?keyword=字节跳动&limit=5`
    - `/api/v1/companies/fuzzy-search?keyword=阿里巴巴`
    
    **返回字段说明:**
    - `name`: 完整企业名称
    - `credit_code`: 统一社会信用代码
    - `legal_person`: 法定代表人
    - `registered_capital`: 注册资本
    - `establishment_date`: 成立日期
    - `status`: 经营状态
    - `industry`: 所属行业
    - `source`: 数据来源平台
    - `source_url`: 详情页链接
    - `relevance_score`: 相关度评分（0-100）
    """
    logger.info("fuzzy_search_requested", keyword=keyword, limit=limit)
    
    try:
        # 执行搜索
        result = await search_companies(keyword=keyword, limit=limit, use_cache=True)
        
        # 构建响应
        companies_data = result.get("companies", [])
        
        # 转换为Pydantic模型列表
        companies = [
            CompanyBriefInfo(
                name=c.get("name", ""),
                credit_code=c.get("credit_code"),
                legal_person=c.get("legal_person"),
                registered_capital=c.get("registered_capital"),
                establishment_date=c.get("establishment_date"),
                status=c.get("status"),
                industry=c.get("industry"),
                source=c.get("source", ""),
                source_url=c.get("source_url"),
                relevance_score=c.get("relevance_score", 0.0)
            )
            for c in companies_data
        ]
        
        response = CompanyFuzzySearchResponse(
            keyword=result.get("keyword", keyword),
            total=len(companies),
            companies=companies,
            sources_used=result.get("sources_used"),
            error=result.get("error")
        )
        
        logger.info(
            "fuzzy_search_completed",
            keyword=keyword,
            total=response.total,
            sources=response.sources_used
        )
        
        return response
        
    except Exception as e:
        logger.error("fuzzy_search_failed", keyword=keyword, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"搜索失败: {str(e)}"
        )


@router.get("/company/fuzzy-match")
async def fuzzy_match_company(company_name: str = Query(..., min_length=2, max_length=100, description="企业名称关键词")):
    """
    企业模糊匹配（CLI专用）
    
    用于CLI工具的企业名称验证和匹配，返回匹配的企业候选列表。
    这个端点是 fuzzy-search 的兼容版本，返回格式适配CLI需求。
    
    **示例:**
    - `/api/v1/company/fuzzy-match?company_name=字节跳动`
    - `/api/v1/company/fuzzy-match?company_name=中农网`
    """
    logger.info("fuzzy_match_requested", company_name=company_name)
    
    try:
        # 调用搜索服务
        result = await search_companies(keyword=company_name, limit=10, use_cache=False)
        
        companies_data = result.get("companies", [])
        sources_used = result.get("sources_used", [])
        
        # 如果没有找到企业
        if not companies_data:
            return {
                "success": False,
                "message": result.get("message", "未找到相关企业"),
                "suggestions": [
                    "尝试使用企业完整名称",
                    "检查关键词拼写",
                    "使用企业简称或品牌名"
                ],
                "candidates": [],
                "data_sources": sources_used
            }
        
        # 转换为CLI格式
        candidates = []
        for c in companies_data:
            extra_info = {}
            if c.get("legal_person"):
                extra_info["法定代表人"] = c["legal_person"]
            if c.get("registered_capital"):
                extra_info["注册资本"] = c["registered_capital"]
            if c.get("establishment_date"):
                extra_info["成立日期"] = c["establishment_date"]
            if c.get("status"):
                extra_info["经营状态"] = c["status"]
            
            candidate = {
                "name": c.get("name", ""),
                "source": c.get("source", ""),
                "match_score": c.get("relevance_score", 0),
                "extra_info": extra_info,
                "is_inferred": False
            }
            candidates.append(candidate)
        
        # 判断是否有精确匹配
        exact_match = any(
            c.get("name", "").lower() == company_name.lower() or
            company_name.lower() in c.get("name", "").lower()
            for c in companies_data
        )
        
        if len(candidates) == 1:
            message = f"找到1个匹配的企业"
        elif exact_match:
            message = f"找到 {len(candidates)} 个匹配结果，包含精确匹配"
        else:
            message = f"找到 {len(candidates)} 个相似企业"
        
        return {
            "success": True,
            "message": message,
            "candidates": candidates,
            "data_sources": sources_used,
            "keyword": result.get("keyword", company_name),
            "total": len(candidates)
        }
        
    except Exception as e:
        logger.error("fuzzy_match_failed", company_name=company_name, error=str(e))
        return {
            "success": False,
            "message": f"搜索失败: {str(e)}",
            "candidates": [],
            "data_sources": []
        }


@router.get("/companies/search-sources")
async def get_search_sources():
    """
    获取企业搜索数据源状态
    
    返回所有可用数据源的当前状态，包括是否已配置API密钥等信息。
    
    **返回示例:**
    ```json
    {
      "sources": [
        {"name": "爱企查", "enabled": true, "available": true, "priority": 10},
        {"name": "天眼查", "enabled": true, "available": false, "priority": 20},
        {"name": "企查查", "enabled": true, "available": false, "priority": 30},
        {"name": "网页搜索", "enabled": true, "available": true, "priority": 100}
      ]
    }
    ```
    """
    try:
        service = await get_company_search_service()
        sources_status = await service.get_source_status()
        
        return {
            "sources": [
                CompanySearchSourceStatus(
                    name=s["name"],
                    enabled=s["enabled"],
                    available=s["available"],
                    priority=s["priority"]
                )
                for s in sources_status
            ]
        }
        
    except Exception as e:
        logger.error("get_sources_status_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取数据源状态失败: {str(e)}"
        )


@router.post("/companies/search-cache/clear")
async def clear_search_cache():
    """
    清除企业搜索缓存
    
    清除所有企业模糊搜索的缓存数据。
    """
    try:
        service = await get_company_search_service()
        count = await service.cache.clear_all()
        
        logger.info("search_cache_cleared", count=count)
        return {
            "success": True,
            "message": f"搜索缓存已清除，共清除 {count} 条缓存"
        }
        
    except Exception as e:
        logger.error("clear_cache_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清除缓存失败: {str(e)}"
        )


@router.get("/companies/search-debug")
async def debug_search(
    keyword: str = Query(..., min_length=2, description="搜索关键词"),
    include_name_resolution: bool = Query(True, description="是否包含名称解析调试"),
    include_raw_html: bool = Query(False, description="是否包含原始HTML片段")
):
    """
    调试企业搜索 - 返回详细的搜索过程信息
    
    用于诊断搜索问题，显示每个数据源的原始返回和过滤情况，
    以及企业名称解析过程的详细信息。
    """
    from app.tools.search.aggregator import search_aggregator
    from app.tools.search.enterprise_search import enterprise_search_tool
    from app.tools.search.company_name_resolver import company_name_resolver
    
    debug_info = {
        "keyword": keyword,
        "timestamp": datetime.now().isoformat(),
        "sources_status": [],
        "name_resolution": {},
        "aggregator_raw_results": [],
        "enterprise_search_results": [],
        "company_search_results": [],
    }
    
    try:
        # 1. 检查数据源状态
        service = await get_company_search_service()
        sources_status = await service.get_source_status()
        debug_info["sources_status"] = sources_status
        
        # 2. 测试企业名称解析
        if include_name_resolution:
            try:
                await company_name_resolver.initialize()
                resolved_name = await company_name_resolver.resolve_full_name(keyword)
                debug_info["name_resolution"] = {
                    "input": keyword,
                    "resolved": resolved_name,
                    "changed": resolved_name != keyword if resolved_name else False,
                    "sources_tried": list(company_name_resolver.SOURCES.keys())
                }
            except Exception as e:
                debug_info["name_resolution_error"] = str(e)
        
        # 3. 测试搜索聚合器（原始搜索结果）
        try:
            raw_results = await search_aggregator.search_enterprise(
                keyword, max_results=5, timeout=15.0
            )
            debug_info["aggregator_raw_results"] = [
                {
                    "title": r.get("title", "")[:100],
                    "url": r.get("url", ""),
                    "content_preview": r.get("content", "")[:200] if r.get("content") else "",
                    "search_tool": r.get("_search_tool", "unknown"),
                    "composite_score": r.get("_composite_score", 0),
                    "sources": r.get("_sources", []),
                }
                for r in raw_results[:10]
            ]
            debug_info["aggregator_count"] = len(raw_results)
        except Exception as e:
            debug_info["aggregator_error"] = str(e)
        
        # 4. 测试企业搜索工具
        try:
            if enterprise_search_tool.enabled:
                enterprise_results = await enterprise_search_tool.search_companies(
                    keyword, max_results=5
                )
                debug_info["enterprise_search_results"] = [
                    {
                        "name": r.get("name", ""),
                        "source": r.get("source", ""),
                        "matched_name": r.get("matched_name"),
                        "aliases": r.get("aliases", []),
                        "url": r.get("url", "")[:100] if include_raw_html else None,
                    }
                    for r in enterprise_results[:5]
                ]
                debug_info["enterprise_search_count"] = len(enterprise_results)
            else:
                debug_info["enterprise_search_error"] = "Enterprise search tool not enabled (no TAVILY_API_KEY)"
        except Exception as e:
            debug_info["enterprise_search_error"] = str(e)
        
        # 5. 测试完整的企业搜索服务
        try:
            search_result = await service.search(
                keyword=keyword, limit=5, use_cache=False
            )
            companies = search_result.get("companies", [])[:5]
            debug_info["company_search_results"] = [
                {
                    "name": c.get("name", ""),
                    "matched_name": c.get("matched_name"),
                    "aliases": c.get("aliases", []),
                    "core_name": c.get("core_name"),
                    "source": c.get("source", ""),
                    "credit_code": c.get("credit_code"),
                    "legal_person": c.get("legal_person"),
                    "relevance_score": c.get("relevance_score"),
                    "_trust_level": c.get("_trust_level"),
                    "_label": c.get("_label"),
                }
                for c in companies
            ]
            debug_info["company_search_sources_used"] = search_result.get("sources_used", [])
            debug_info["company_search_source_results"] = search_result.get("source_results", {})
            debug_info["company_search_message"] = search_result.get("message")
            debug_info["company_search_data_quality"] = search_result.get("data_quality", {})
        except Exception as e:
            debug_info["company_search_error"] = str(e)
        
        return debug_info
        
    except Exception as e:
        logger.error("debug_search_failed", keyword=keyword, error=str(e))
        return {
            "keyword": keyword,
            "error": str(e),
            "sources_status": debug_info.get("sources_status", [])
        }


# ============== 搜索会话管理 API ==============

@router.post("/session/create", response_model=SearchSessionResponse)
async def create_search_session(request: SearchSessionCreate):
    """
    创建搜索会话
    
    创建一个新的搜索会话并执行企业模糊搜索。
    会话会缓存搜索结果，便于后续选择企业进行深度调研。
    
    **请求体:**
    - keyword: 搜索关键词（2-100字符）
    
    **返回:**
    - session_id: 会话ID（用于后续操作）
    - keyword: 搜索关键词
    - companies: 搜索到的企业列表
    - researched_count: 已调研企业数量
    - research_history: 调研历史记录
    """
    logger.info("create_session_requested", keyword=request.keyword)
    
    try:
        session = await search_session_manager.create_session(request.keyword)
        
        # 转换为响应模型
        companies = [
            SearchSessionCompany(
                name=c.get("name", ""),
                aliases=c.get("aliases", []),
                matched_name=c.get("matched_name"),
                relevance_score=c.get("relevance_score", 0.0),
                completeness_score=c.get("completeness_score", 0.0),
                source=c.get("source", ""),
                source_url=c.get("source_url"),
                is_researched=c.get("is_researched", False),
                research_task_id=c.get("research_task_id"),
            )
            for c in session.searched_companies
        ]
        
        return SearchSessionResponse(
            session_id=session.session_id,
            keyword=session.keyword,
            companies=companies,
            researched_count=0,
            research_history=[],
            created_at=session.created_at,
            last_active=session.last_active,
        )
        
    except Exception as e:
        logger.error("create_session_failed", keyword=request.keyword, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建会话失败: {str(e)}"
        )


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """
    获取会话信息
    
    返回会话的完整信息，包括搜索到的企业列表和调研历史。
    """
    session = await search_session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在或已过期: {session_id}"
        )
    
    return session.to_dict()


@router.get("/session/{session_id}/companies")
async def get_session_companies(session_id: str):
    """
    获取会话中的企业列表
    
    返回当前会话搜索到的所有企业，并标记哪些已完成调研。
    用于"返回企业列表"功能。
    """
    session = await search_session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在或已过期: {session_id}"
        )
    
    companies = await search_session_manager.get_session_companies(session_id)
    
    return {
        "session_id": session_id,
        "keyword": session.keyword,
        "total": len(companies),
        "companies": [
            SearchSessionCompany(
                name=c.get("name", ""),
                aliases=c.get("aliases", []),
                matched_name=c.get("matched_name"),
                relevance_score=c.get("relevance_score", 0.0),
                completeness_score=c.get("completeness_score", 0.0),
                source=c.get("source", ""),
                source_url=c.get("source_url"),
                is_researched=c.get("is_researched", False),
                research_task_id=c.get("research_task_id"),
            )
            for c in companies
        ]
    }


@router.post("/session/{session_id}/research")
async def start_session_research(
    session_id: str,
    request: SessionResearchRequest,
    background_tasks: BackgroundTasks
):
    """
    在会话中发起企业调研
    
    对会话中的某个企业发起深度调研。
    调研完成后，结果会保存在会话历史中，便于后续查看。
    
    **请求体:**
    - company_name: 要调研的企业名称
    - deep_research: 是否启用深度调研（默认true）
    """
    session = await search_session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在或已过期: {session_id}"
        )
    
    # 检查企业是否在搜索结果中
    company = session.get_company_by_name(request.company_name)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"企业 '{request.company_name}' 不在当前会话的搜索结果中"
        )
    
    # 创建调研任务
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    
    # 添加调研记录
    await search_session_manager.add_research_record(
        session_id=session_id,
        company_name=request.company_name,
        task_id=task_id,
        status="processing"
    )
    
    # 存储任务状态
    async with task_store_lock:
        task_store[task_id] = {
            "company_name": request.company_name,
            "session_id": session_id,
            "search_types": ["basic", "reviews", "salary", "news", "risks"],
            "status": "processing",
            "progress": 0,
            "result": None,
            "gpt_researcher_used": False,
        }
    
    # 启动后台调研任务
    background_tasks.add_task(
        _execute_session_research,
        task_id,
        session_id,
        request.company_name,
        request.deep_research
    )
    
    logger.info(
        "session_research_started",
        session_id=session_id,
        company_name=request.company_name,
        task_id=task_id
    )
    
    return TaskResponse(
        task_id=task_id,
        status="processing",
        message=f"企业 '{request.company_name}' 调研任务已创建",
        estimated_seconds=30,
    )


async def _execute_session_research(
    task_id: str,
    session_id: str,
    company_name: str,
    deep_research: bool = True
):
    """执行会话内调研任务"""
    search_types = ["basic", "reviews", "salary", "news", "risks"]
    
    try:
        # 执行调研（复用现有逻辑）
        await _execute_research(task_id, company_name, search_types, deep_research)
        
        # 获取任务结果
        async with task_store_lock:
            task_data = task_store.get(task_id, {})
        
        # 更新会话中的调研状态
        if task_data.get("status") == "completed":
            result = task_data.get("result", {})
            summary = result.get("summary", "")[:200] if result.get("summary") else None
            
            await search_session_manager.update_research_status(
                session_id=session_id,
                task_id=task_id,
                status="completed",
                report_summary=summary,
                result=result
            )
        else:
            await search_session_manager.update_research_status(
                session_id=session_id,
                task_id=task_id,
                status="failed",
                report_summary=task_data.get("error")
            )
            
    except Exception as e:
        logger.error(
            "session_research_failed",
            session_id=session_id,
            task_id=task_id,
            error=str(e)
        )
        await search_session_manager.update_research_status(
            session_id=session_id,
            task_id=task_id,
            status="failed",
            report_summary=str(e)
        )


@router.get("/session/{session_id}/history")
async def get_session_history(session_id: str):
    """
    获取会话调研历史
    
    返回当前会话中所有已调研的企业及其状态。
    用于"查看已调研企业"功能。
    """
    session = await search_session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在或已过期: {session_id}"
        )
    
    history = await search_session_manager.get_research_history(session_id)
    
    return {
        "session_id": session_id,
        "keyword": session.keyword,
        "total": len(history),
        "history": history
    }


@router.get("/session/{session_id}/research/{company_name}")
async def get_session_research_result(session_id: str, company_name: str):
    """
    获取会话中某企业的调研结果
    
    如果该企业已完成调研，返回完整的调研结果。
    """
    session = await search_session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在或已过期: {session_id}"
        )
    
    result = await search_session_manager.get_research_result(session_id, company_name)
    
    if not result:
        # 检查是否正在调研中
        task_id = session.get_research_task_id(company_name)
        if task_id:
            async with task_store_lock:
                task_data = task_store.get(task_id, {})
            
            if task_data.get("status") == "processing":
                return {
                    "status": "processing",
                    "task_id": task_id,
                    "progress": task_data.get("progress", 0),
                    "message": f"企业 '{company_name}' 正在调研中..."
                }
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"企业 '{company_name}' 尚未完成调研"
        )
    
    return {
        "status": "completed",
        "company_name": company_name,
        "result": result
    }


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    删除搜索会话
    
    手动删除会话及其所有数据。
    """
    success = await search_session_manager.delete_session(session_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在: {session_id}"
        )
    
    return {
        "success": True,
        "message": f"会话 {session_id} 已删除"
    }


@router.get("/sessions/stats")
async def get_sessions_stats():
    """
    获取会话管理统计信息

    返回当前活跃会话数量、搜索企业总数等统计数据。
    """
    return search_session_manager.get_stats()
