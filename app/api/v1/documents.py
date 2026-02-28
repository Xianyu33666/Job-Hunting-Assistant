"""
文档处理API路由
支持上传、解析和分析职位描述、简历等文档
"""
import os
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.logging import get_logger
from app.integrations.docling.parser import docling_integration
from app.integrations.markitdown.converter import markitdown_integration
from app.models.schemas import DocumentAnalysisRequest, DocumentAnalysisResponse
from app.services.llm.factory import llm_factory

logger = get_logger(__name__)

# 创建路由
router = APIRouter()  # 前缀在 main.py 中统一设置

# 支持的文件格式
SUPPORTED_FORMATS = {
    ".pdf", ".docx", ".doc", ".pptx", ".ppt",
    ".xlsx", ".xls", ".txt", ".md", ".html"
}

# 最大文件大小 (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024

# 临时文件存储
UPLOAD_DIR = Path(tempfile.gettempdir()) / "job_hunting_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/documents/upload", response_model=DocumentAnalysisResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = "auto",
    use_docling: bool = True,
    use_markitdown: bool = True
):
    """
    上传并解析文档
    
    支持PDF、Word、Excel、PPT等格式，自动提取内容
    """
    try:
        # 验证文件格式
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件格式: {file_ext}。支持的格式: {', '.join(SUPPORTED_FORMATS)}"
            )
        
        # 读取文件内容
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"文件大小超过限制 (最大 {MAX_FILE_SIZE // 1024 // 1024}MB)"
            )
        
        # 生成唯一文件名
        file_id = str(uuid.uuid4())
        file_path = UPLOAD_DIR / f"{file_id}{file_ext}"
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(content)
        
        logger.info(
            "document_uploaded",
            file_id=file_id,
            filename=file.filename,
            size=len(content)
        )
        
        # 解析文档
        parse_results = {}
        
        # 使用Docling解析
        if use_docling and docling_integration.is_available:
            logger.info("parsing_with_docling", file_id=file_id)
            docling_result = docling_integration.parse_document(
                file_path,
                extract_tables=True,
                extract_images=False
            )
            parse_results["docling"] = docling_result
        
        # 使用MarkItDown解析
        if use_markitdown and markitdown_integration.is_available:
            logger.info("parsing_with_markitdown", file_id=file_id)
            markitdown_result = markitdown_integration.convert_document(file_path)
            parse_results["markitdown"] = markitdown_result
        
        # 选择最佳结果
        best_content = None
        best_source = None
        
        if parse_results.get("docling", {}).get("success"):
            best_content = parse_results["docling"]["content"]
            best_source = "docling"
        elif parse_results.get("markitdown", {}).get("success"):
            best_content = parse_results["markitdown"]["content"]
            best_source = "markitdown"
        
        if not best_content:
            error_msg = "所有解析器都失败了"
            if parse_results:
                errors = [f"{k}: {v.get('error')}" for k, v in parse_results.items()]
                error_msg += f" ({', '.join(errors)})"
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=error_msg
            )
        
        # 自动检测文档类型
        detected_type = document_type
        if document_type == "auto":
            detected_type = _detect_document_type(best_content)
        
        return DocumentAnalysisResponse(
            document_id=file_id,
            filename=file.filename,
            document_type=detected_type,
            content=best_content[:5000] if best_content else "",  # 限制返回内容长度
            content_length=len(best_content) if best_content else 0,
            parser_used=best_source,
            metadata={
                "file_size": len(content),
                "file_ext": file_ext,
                "parse_results": {
                    k: {"success": v.get("success", False)} 
                    for k, v in parse_results.items()
                }
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("document_upload_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档处理失败: {str(e)}"
        )


@router.post("/documents/analyze-jd", response_model=DocumentAnalysisResponse)
async def analyze_job_description(
    file: UploadFile = File(...),
    analyze_with_ai: bool = True
):
    """
    上传并分析职位描述(JD)
    
    自动提取职位要求、薪资范围、技能要求等关键信息
    """
    try:
        # 先上传文档
        result = await upload_document(
            file=file,
            document_type="job_description",
            use_docling=True,
            use_markitdown=True
        )
        
        if not analyze_with_ai:
            return result
        
        # 使用AI分析JD
        content = result.content
        
        analysis_prompt = f"""请分析以下职位描述，提取关键信息：

{content[:3000]}

请以JSON格式返回以下信息：
{{
    "job_title": "职位名称",
    "department": "所属部门",
    "salary_range": "薪资范围",
    "location": "工作地点",
    "employment_type": "工作类型（全职/兼职/实习等）",
    "required_skills": ["技能1", "技能2", ...],
    "required_experience": "经验要求",
    "required_education": "学历要求",
    "responsibilities": "主要职责",
    "benefits": "福利待遇",
    "company_culture": "企业文化",
    "red_flags": ["潜在问题1", ...],
    "match_suggestions": "求职建议"
}}"""
        
        messages = [
            {"role": "system", "content": "你是一个专业的职位分析师，擅长提取职位描述中的关键信息。"},
            {"role": "user", "content": analysis_prompt}
        ]
        
        ai_analysis = await llm_factory.chat(messages)
        
        # 更新结果
        result.analysis = ai_analysis
        
        logger.info(
            "jd_analysis_completed",
            document_id=result.document_id,
            filename=result.filename
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("jd_analysis_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"职位描述分析失败: {str(e)}"
        )


@router.post("/documents/analyze-resume", response_model=DocumentAnalysisResponse)
async def analyze_resume(
    file: UploadFile = File(...),
    target_job: Optional[str] = None,
    analyze_with_ai: bool = True
):
    """
    上传并分析简历
    
    提取个人信息、工作经历、技能等，并可针对目标职位给出匹配建议
    """
    try:
        # 先上传文档
        result = await upload_document(
            file=file,
            document_type="resume",
            use_docling=True,
            use_markitdown=True
        )
        
        if not analyze_with_ai:
            return result
        
        # 使用AI分析简历
        content = result.content
        
        target_job_prompt = f"""
目标职位：{target_job}
""" if target_job else ""
        
        analysis_prompt = f"""请分析以下简历，提取关键信息：

{content[:3000]}

{target_job_prompt}

请以JSON格式返回以下信息：
{{
    "personal_info": {{
        "name": "姓名",
        "contact": "联系方式",
        "location": "所在地"
    }},
    "summary": "个人简介",
    "work_experience": [
        {{
            "company": "公司名称",
            "position": "职位",
            "duration": "工作时间",
            "highlights": "工作亮点"
        }}
    ],
    "education": [
        {{
            "school": "学校",
            "degree": "学位",
            "major": "专业",
            "graduation": "毕业时间"
        }}
    ],
    "skills": ["技能1", "技能2", ...],
    "certifications": ["证书1", ...],
    "strengths": ["优势1", "优势2", ...],
    "areas_for_improvement": ["改进点1", ...],
    "career_suggestions": "职业发展建议",
    "job_match_analysis": "与目标职位的匹配度分析（如提供）"
}}"""
        
        messages = [
            {"role": "system", "content": "你是一个专业的简历分析师和职业规划师。"},
            {"role": "user", "content": analysis_prompt}
        ]
        
        ai_analysis = await llm_factory.chat(messages)
        
        # 更新结果
        result.analysis = ai_analysis
        
        logger.info(
            "resume_analysis_completed",
            document_id=result.document_id,
            filename=result.filename
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("resume_analysis_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"简历分析失败: {str(e)}"
        )


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """
    获取已上传文档的内容
    """
    # 查找文档文件
    matching_files = list(UPLOAD_DIR.glob(f"{document_id}.*"))
    if not matching_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    file_path = matching_files[0]
    
    # 重新解析文档
    if docling_integration.is_available:
        result = docling_integration.parse_document(file_path)
    elif markitdown_integration.is_available:
        result = markitdown_integration.convert_document(file_path)
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="文档解析服务不可用"
        )
    
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档解析失败: {result.get('error')}"
        )
    
    return {
        "document_id": document_id,
        "filename": file_path.name,
        "content": result["content"],
        "metadata": result.get("metadata", {})
    }


@router.get("/documents/{document_id}/download")
async def download_document(document_id: str):
    """
    下载原始文档
    """
    matching_files = list(UPLOAD_DIR.glob(f"{document_id}.*"))
    if not matching_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    file_path = matching_files[0]
    
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/octet-stream"
    )


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """
    删除已上传的文档
    """
    matching_files = list(UPLOAD_DIR.glob(f"{document_id}.*"))
    if not matching_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    # 删除文件
    for file_path in matching_files:
        try:
            file_path.unlink()
            logger.info("document_deleted", file_path=str(file_path))
        except Exception as e:
            logger.error("document_delete_failed", file_path=str(file_path), error=str(e))
    
    return {"success": True, "message": "文档已删除"}


@router.get("/documents/supported-formats")
async def get_supported_formats():
    """
    获取支持的文档格式
    """
    return {
        "supported_formats": list(SUPPORTED_FORMATS),
        "max_file_size_mb": MAX_FILE_SIZE // 1024 // 1024,
        "parsers": {
            "docling": {
                "available": docling_integration.is_available,
                "features": ["表格提取", "结构化解析"]
            },
            "markitdown": {
                "available": markitdown_integration.is_available,
                "features": ["多格式支持", "快速转换"]
            }
        }
    }


def _detect_document_type(content: str) -> str:
    """自动检测文档类型"""
    content_lower = content.lower()
    
    # JD关键词
    jd_keywords = ["职位", "岗位", "要求", "职责", "薪资", "福利", "工作经验", "学历要求", "job description", "requirements"]
    if any(keyword in content_lower for keyword in jd_keywords):
        return "job_description"
    
    # 简历关键词
    resume_keywords = ["姓名", "联系方式", "工作经历", "教育背景", "技能", "项目经验", "self-introduction", "experience"]
    if any(keyword in content_lower for keyword in resume_keywords):
        return "resume"
    
    return "unknown"
