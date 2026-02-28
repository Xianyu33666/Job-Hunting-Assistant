"""
企业对比API路由
支持多家企业的对比分析
"""
import asyncio
from asyncio import Lock
from datetime import datetime
import uuid
from typing import List

from fastapi import APIRouter, HTTPException, status

from app.agents.company_research import company_research_agent
from app.core.logging import get_logger
from app.models.schemas import (
    CompanyComparisonRequest,
    CompanyComparisonResponse,
    CompanyComparisonResult,
)
from app.services.llm.factory import llm_factory
from app.services.report.generator import report_generator

logger = get_logger(__name__)

# 创建路由
router = APIRouter()  # 前缀在 main.py 中统一设置

# 对比任务存储
comparison_tasks: dict = {}
comparison_tasks_lock = Lock()


@router.post("/company/compare", response_model=CompanyComparisonResponse)
async def compare_companies(request: CompanyComparisonRequest):
    """
    对比多家企业
    
    支持2-5家企业的多维度对比分析
    """
    try:
        # 验证企业数量
        if len(request.company_names) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="至少需要提供2家企业进行对比"
            )
        
        if len(request.company_names) > 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="最多支持5家企业同时对比"
            )
        
        logger.info(
            "company_comparison_requested",
            companies=request.company_names,
            comparison_aspects=request.comparison_aspects
        )
        
        # 生成任务ID（使用UUID确保唯一性）
        task_id = f"compare_{uuid.uuid4().hex[:8]}"
        
        # 存储任务初始状态
        comparison_tasks[task_id] = {
                "company_names": request.company_names,
                "comparison_aspects": request.comparison_aspects,
                "status": "processing",
                "progress": 0,
                "results": {},
                "comparison_report": None,
                "error": None,
            }
        
        # 异步执行对比任务
        asyncio.create_task(
            _execute_comparison(
                task_id=task_id,
                company_names=request.company_names,
                comparison_aspects=request.comparison_aspects,
                focus_areas=request.focus_areas
            )
        )
        
        return CompanyComparisonResponse(
            task_id=task_id,
            status="processing",
            message=f"已开始对比 {len(request.company_names)} 家企业，请使用任务ID查询结果",
            estimated_seconds=len(request.company_names) * 45,
            company_names=request.company_names
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("company_comparison_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建对比任务失败: {str(e)}"
        )


async def _execute_comparison(
    task_id: str,
    company_names: List[str],
    comparison_aspects: List[str],
    focus_areas: List[str]
):
    """执行企业对比任务"""
    try:
        # 搜索所有企业信息
        company_results = {}
        total_companies = len(company_names)
        
        for idx, company_name in enumerate(company_names):
            try:
                logger.info(
                    "researching_company_for_comparison",
                    task_id=task_id,
                    company=company_name,
                    progress=f"{idx + 1}/{total_companies}"
                )
                
                # 构建搜索类型
                search_types = ["basic"]
                if "work_environment" in comparison_aspects:
                    search_types.append("reviews")
                if "salary_benefits" in comparison_aspects:
                    search_types.append("salary")
                if "company_news" in comparison_aspects:
                    search_types.append("news")
                if "risks" in comparison_aspects:
                    search_types.append("risks")
                
                # 调研企业
                result = await company_research_agent.research(
                    company_name=company_name,
                    search_types=search_types,
                    deep_research=True  # 对比时使用深度调研
                )
                
                company_results[company_name] = result
                
                # 更新进度（使用锁保护）
                async with comparison_tasks_lock:
                    comparison_tasks[task_id]["progress"] = int((idx + 1) / total_companies * 60)
                    comparison_tasks[task_id]["results"][company_name] = result
                
            except Exception as e:
                logger.error(
                    "company_research_for_comparison_failed",
                    task_id=task_id,
                    company=company_name,
                    error=str(e)
                )
                company_results[company_name] = {
                    "status": "failed",
                    "error": str(e)
                }
        
        # 更新进度
        async with comparison_tasks_lock:
            comparison_tasks[task_id]["progress"] = 70
        
        # 生成对比分析
        logger.info("generating_comparison_analysis", task_id=task_id)
        comparison_report = await _generate_comparison_analysis(
            company_results=company_results,
            comparison_aspects=comparison_aspects,
            focus_areas=focus_areas
        )
        
        async with comparison_tasks_lock:
            comparison_tasks[task_id]["comparison_report"] = comparison_report
            comparison_tasks[task_id]["progress"] = 90
        
        # 生成对比表格数据
        comparison_table = _generate_comparison_table(
            company_results=company_results,
            comparison_aspects=comparison_aspects
        )
        
        async with comparison_tasks_lock:
            comparison_tasks[task_id]["comparison_table"] = comparison_table
            comparison_tasks[task_id]["status"] = "completed"
            comparison_tasks[task_id]["progress"] = 100
        
        logger.info(
            "company_comparison_completed",
            task_id=task_id,
            companies=len(company_names)
        )
        
    except Exception as e:
        logger.error("comparison_execution_failed", task_id=task_id, error=str(e))
        async with comparison_tasks_lock:
            comparison_tasks[task_id]["status"] = "failed"
            comparison_tasks[task_id]["error"] = str(e)


async def _generate_comparison_analysis(
    company_results: dict,
    comparison_aspects: List[str],
    focus_areas: List[str]
) -> str:
    """生成企业对比分析"""
    try:
        # 构建提示
        companies_info = []
        for company_name, result in company_results.items():
            if result.get("status") == "completed":
                report = result.get("report", {})
                companies_info.append(f"""
【{company_name}】
综合评分: {report.get('overall_score', 'N/A')}/100
数据摘要: {report.get('data_summary', {})}
报告摘要: {report.get('content', '')[:500] if report.get('content') else '无'}
""")
            else:
                companies_info.append(f"""
【{company_name}】
状态: 调研失败
错误: {result.get('error', '未知错误')}
""")
        
        prompt = f"""请对以下企业进行多维度对比分析：

{chr(10).join(companies_info)}

对比维度：
{chr(10).join([f"- {aspect}" for aspect in comparison_aspects])}

关注重点：
{chr(10).join([f"- {area}" for area in focus_areas]) if focus_areas else "- 无特定关注点"}

请从以下几个方面进行对比分析：
1. 综合评分排名和简要评价
2. 各维度详细对比（薪资、工作环境、发展前景、风险等）
3. 每家企业适合的人群类型
4. 最终推荐排序和选择建议

请以结构化的方式输出对比结果。"""
        
        messages = [
            {"role": "system", "content": "你是一个专业的企业对比分析师，擅长多维度比较不同企业。"},
            {"role": "user", "content": prompt}
        ]
        
        analysis = await llm_factory.chat(messages)
        return analysis
        
    except Exception as e:
        logger.error("comparison_analysis_generation_failed", error=str(e))
        return f"对比分析生成失败: {str(e)}"


def _generate_comparison_table(
    company_results: dict,
    comparison_aspects: List[str]
) -> List[dict]:
    """生成对比表格数据"""
    table_data = []
    
    for company_name, result in company_results.items():
        if result.get("status") != "completed":
            continue
        
        report = result.get("report", {})
        data_summary = report.get("data_summary", {})
        
        row = {
            "company_name": company_name,
            "overall_score": report.get("overall_score", 0),
            "salary_data_count": data_summary.get("salary_count", 0),
            "review_count": data_summary.get("review_count", 0),
            "news_count": data_summary.get("news_count", 0),
            "risk_count": data_summary.get("risk_count", 0),
        }
        
        table_data.append(row)
    
    # 按评分排序
    table_data.sort(key=lambda x: x["overall_score"], reverse=True)
    
    return table_data


@router.get("/company/compare/{task_id}", response_model=CompanyComparisonResult)
async def get_comparison_result(task_id: str):
    """
    获取企业对比结果
    
    根据任务ID查询对比进度和结果
    """
    async with comparison_tasks_lock:
        if task_id not in comparison_tasks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对比任务不存在"
            )
        
        # 复制数据避免在锁外访问共享资源
        task = dict(comparison_tasks[task_id])
    
    return CompanyComparisonResult(
        task_id=task_id,
        status=task["status"],
        progress=task["progress"],
        company_names=task["company_names"],
        comparison_aspects=task["comparison_aspects"],
        comparison_table=task.get("comparison_table", []),
        comparison_report=task.get("comparison_report"),
        error=task.get("error")
    )


@router.get("/company/compare/{task_id}/download")
async def download_comparison_report(
    task_id: str,
    format: str = "markdown"
):
    """
    下载企业对比报告
    
    支持格式: PDF, Word, Markdown
    """
    from fastapi.responses import FileResponse
    
    async with comparison_tasks_lock:
        if task_id not in comparison_tasks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对比任务不存在"
            )
        
        # 复制数据避免在锁外访问共享资源
        task = dict(comparison_tasks[task_id])
    
    if task.get("status") != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="对比分析尚未完成"
        )
    
    try:
        # 构建对比报告数据
        company_names = "_".join(task["company_names"])
        comparison_report = task.get("comparison_report", "")
        comparison_table = task.get("comparison_table", [])
        
        # 生成Markdown格式的对比报告
        markdown_content = f"""# 企业对比分析报告

## 对比企业
{chr(10).join([f"- {name}" for name in task["company_names"]])}

## 对比维度
{chr(10).join([f"- {aspect}" for aspect in task["comparison_aspects"]])}

## 对比表格

| 企业名称 | 综合评分 | 薪资数据 | 员工评价 | 新闻舆情 | 风险数量 |
|---------|---------|---------|---------|---------|---------|
"""
        
        for row in comparison_table:
            markdown_content += f"| {row['company_name']} | {row['overall_score']} | {row['salary_data_count']} | {row['review_count']} | {row['news_count']} | {row['risk_count']} |\n"
        
        markdown_content += f"""

## 详细对比分析

{comparison_report}

---

*报告生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
*本报告仅供参考，数据来源于公开网络信息*
"""
        
        # 构建报告数据
        report_data = {
            "company_name": f"对比_{company_names}",
            "generated_at": datetime.now().isoformat(),
            "overall_score": max([r.get("overall_score", 0) for r in comparison_table]) if comparison_table else 0,
            "content": markdown_content,
            "data_summary": {
                "companies_compared": len(task["company_names"]),
                "comparison_aspects": len(task["comparison_aspects"])
            }
        }
        
        # 导出报告
        export_result = report_generator.export_report(
            report=report_data,
            format=format
        )
        
        if not export_result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"导出失败: {export_result.get('error')}"
            )
        
        file_path = export_result.get("file_path")
        file_name = export_result.get("file_name")
        
        # 确定MIME类型
        mime_types = {
            "pdf": "application/pdf",
            "word": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "markdown": "text/markdown",
            "md": "text/markdown"
        }
        
        return FileResponse(
            path=file_path,
            filename=file_name,
            media_type=mime_types.get(format.lower(), "application/octet-stream")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("comparison_report_download_failed", task_id=task_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载对比报告失败: {str(e)}"
        )


@router.get("/company/compare-aspects")
async def get_comparison_aspects():
    """
    获取支持的对比维度
    """
    return {
        "aspects": [
            {
                "id": "overall",
                "name": "综合评价",
                "description": "企业的综合评分和整体评价"
            },
            {
                "id": "salary_benefits",
                "name": "薪资福利",
                "description": "薪资水平、福利待遇、奖金制度等"
            },
            {
                "id": "work_environment",
                "name": "工作环境",
                "description": "工作氛围、企业文化、团队关系等"
            },
            {
                "id": "career_development",
                "name": "职业发展",
                "description": "晋升机会、培训体系、发展前景等"
            },
            {
                "id": "company_news",
                "name": "公司动态",
                "description": "近期新闻、发展趋势、行业地位等"
            },
            {
                "id": "risks",
                "name": "风险提示",
                "description": "劳务纠纷、法律风险、负面舆情等"
            }
        ]
    }
