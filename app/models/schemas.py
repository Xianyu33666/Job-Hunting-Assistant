"""
数据模型定义
"""
from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class RiskType(str, Enum):
    """风险类型"""
    LEGAL = "legal"                    # 法律纠纷
    LABOR = "labor"                    # 劳务纠纷
    FINANCIAL = "financial"            # 财务风险
    REPUTATION = "reputation"          # 声誉风险
    OPERATION = "operation"            # 经营风险


class RiskSeverity(str, Enum):
    """风险严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReportStatus(str, Enum):
    """报告状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SearchType(str, Enum):
    """搜索类型"""
    BASIC = "basic"                    # 基础信息
    REVIEWS = "reviews"                # 评价信息
    SALARY = "salary"                  # 薪资数据
    NEWS = "news"                      # 新闻舆情
    RISKS = "risks"                    # 风险信息


# ============== 请求模型 ==============

class CompanySearchRequest(BaseModel):
    """企业搜索请求"""
    company_name: str = Field(..., description="企业名称", min_length=2, max_length=100)
    include_basic_info: bool = Field(True, description="是否包含基础信息")
    include_reviews: bool = Field(True, description="是否包含评价信息")
    include_salary: bool = Field(True, description="是否包含薪资数据")
    include_news: bool = Field(True, description="是否包含新闻舆情")
    include_risks: bool = Field(True, description="是否包含风险信息")
    focus_areas: Optional[List[str]] = Field(None, description="重点关注领域")
    deep_research: bool = Field(True, description="是否启用GPT-Researcher深度调研")


class ReportGenerateRequest(BaseModel):
    """报告生成请求"""
    company_name: str = Field(..., description="企业名称")
    report_type: str = Field("comprehensive", description="报告类型")
    focus_areas: Optional[List[str]] = Field(None, description="重点关注领域")
    format: str = Field("markdown", description="输出格式: markdown, pdf, json")


class JobPlatformScrapeRequest(BaseModel):
    """招聘平台抓取请求"""
    company_name: str = Field(..., description="企业名称", min_length=2, max_length=100)
    platform: str = Field("boss", description="平台类型: boss/lagou/maimai")
    include_reviews: bool = Field(True, description="是否抓取员工评价")
    include_salary: bool = Field(True, description="是否抓取薪资信息")
    include_jobs: bool = Field(True, description="是否抓取职位信息")


class JobPlatformScrapeResponse(BaseModel):
    """招聘平台抓取响应"""
    task_id: str
    status: str
    message: str
    platform: str
    estimated_seconds: int = 60


# ============== 响应模型 ==============

class CompanyBasicInfo(BaseModel):
    """企业基础信息"""
    name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    company_type: Optional[str] = None
    employee_count: Optional[str] = None
    establishment_date: Optional[date] = None
    registered_capital: Optional[str] = None
    legal_representative: Optional[str] = None
    address: Optional[str] = None
    business_scope: Optional[str] = None
    description: Optional[str] = None


class ReviewSummary(BaseModel):
    """评价摘要"""
    average_rating: float = Field(..., ge=0, le=5)
    total_reviews: int
    pros_summary: Optional[str] = None
    cons_summary: Optional[str] = None
    rating_distribution: Optional[Dict[int, int]] = None


class SalaryItem(BaseModel):
    """薪资数据项"""
    position: str
    department: Optional[str] = None
    salary_range: str
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    sample_count: int
    education_requirement: Optional[str] = None
    experience_requirement: Optional[str] = None


class RiskItem(BaseModel):
    """风险信息项"""
    type: RiskType
    severity: RiskSeverity
    title: str
    description: str
    source_url: Optional[str] = None
    occurred_at: Optional[date] = None
    is_resolved: bool = False


class NewsItem(BaseModel):
    """新闻项"""
    title: str
    summary: Optional[str] = None
    source: str
    date: Optional[date] = None
    url: Optional[str] = None
    sentiment: Optional[str] = None  # positive, neutral, negative


class TaskResponse(BaseModel):
    """任务创建响应"""
    task_id: str
    status: str
    message: str
    estimated_seconds: int


class SearchResult(BaseModel):
    """搜索结果"""
    task_id: str
    status: ReportStatus
    progress: int = Field(..., ge=0, le=100)
    company_info: Optional[CompanyBasicInfo] = None
    reviews_summary: Optional[ReviewSummary] = None
    salary_data: Optional[List[SalaryItem]] = None
    risks: Optional[List[RiskItem]] = None
    news_highlights: Optional[List[NewsItem]] = None
    deep_research_used: bool = Field(False, description="是否使用了GPT-Researcher深度调研")
    gpt_researcher_sources: Optional[int] = Field(None, description="GPT-Researcher使用的来源数量")
    generated_at: Optional[datetime] = None
    error_message: Optional[str] = None
    report: Optional[Dict[str, Any]] = Field(None, description="完整调研报告")


class ReportSection(BaseModel):
    """报告章节"""
    title: str
    content: str
    order: int


class CompanyReport(BaseModel):
    """企业调研报告"""
    report_id: str
    company_name: str
    status: ReportStatus
    overall_score: Optional[float] = Field(None, ge=0, le=100)
    summary: Optional[str] = None
    sections: Optional[List[ReportSection]] = None
    risks: Optional[List[RiskItem]] = None
    generated_at: Optional[datetime] = None
    download_url: Optional[str] = None
    preview: Optional[str] = None


# ============== 内部模型 ==============

class SearchTask(BaseModel):
    """搜索任务内部模型"""
    task_id: str = Field(default_factory=lambda: str(uuid4()))
    company_name: str
    search_types: List[SearchType]
    status: ReportStatus = ReportStatus.PENDING
    progress: int = 0
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ============== 企业对比模型 ==============

class CompanyComparisonRequest(BaseModel):
    """企业对比请求"""
    company_names: List[str] = Field(..., description="企业名称列表(2-5家)", min_length=2, max_length=5)
    comparison_aspects: List[str] = Field(
        default=["overall", "salary_benefits", "work_environment"],
        description="对比维度"
    )
    focus_areas: List[str] = Field(default=[], description="关注重点")


class CompanyComparisonResponse(BaseModel):
    """企业对比响应"""
    task_id: str
    status: str
    message: str
    estimated_seconds: int
    company_names: List[str]


class CompanyComparisonResult(BaseModel):
    """企业对比结果"""
    task_id: str
    status: str
    progress: int = Field(..., ge=0, le=100)
    company_names: List[str]
    comparison_aspects: List[str]
    comparison_table: List[Dict[str, Any]] = Field(default=[], description="对比表格数据")
    comparison_report: Optional[str] = Field(None, description="对比分析报告")
    error: Optional[str] = None


class DocumentAnalysisRequest(BaseModel):
    """文档分析请求"""
    document_type: str = Field("auto", description="文档类型: auto/job_description/resume")
    use_docling: bool = Field(True, description="是否使用Docling解析")
    use_markitdown: bool = Field(True, description="是否使用MarkItDown解析")
    analyze_with_ai: bool = Field(True, description="是否使用AI分析")


class DocumentAnalysisResponse(BaseModel):
    """文档分析响应"""
    document_id: str
    filename: str
    document_type: str
    content: str
    content_length: int
    parser_used: str
    metadata: Dict[str, Any]
    analysis: Optional[str] = None


# ============== 企业模糊搜索模型 ==============

class CompanyBriefInfo(BaseModel):
    """企业简要信息（用于模糊搜索返回）"""
    name: str = Field(..., description="规范化后的完整企业名称")
    credit_code: Optional[str] = Field(None, description="统一社会信用代码")
    legal_person: Optional[str] = Field(None, description="法定代表人")
    registered_capital: Optional[str] = Field(None, description="注册资本")
    establishment_date: Optional[str] = Field(None, description="成立日期")
    status: Optional[str] = Field(None, description="经营状态")
    industry: Optional[str] = Field(None, description="所属行业")
    source: str = Field(..., description="数据来源: 爱企查/天眼查/企查查/搜索")
    source_url: Optional[str] = Field(None, description="详情页链接")
    relevance_score: float = Field(..., ge=0, le=100, description="相关度评分 0-100")
    # 新增字段
    aliases: List[str] = Field(default=[], description="别名列表（简称、曾用名等）")
    matched_name: Optional[str] = Field(None, description="原始搜索匹配到的名称")
    completeness_score: float = Field(default=0.0, description="名称完整度评分 0-100")
    region: Optional[str] = Field(None, description="企业所在地区")
    core_name: Optional[str] = Field(None, description="核心名称（去掉地区和公司类型后缀）")


class CompanyFuzzySearchResponse(BaseModel):
    """企业模糊搜索响应"""
    keyword: str = Field(..., description="搜索关键词")
    total: int = Field(..., description="返回结果数量")
    companies: List[CompanyBriefInfo] = Field(..., description="匹配的企业列表")
    sources_used: Optional[List[str]] = Field(None, description="使用的数据源列表")
    error: Optional[str] = Field(None, description="错误信息（如果有）")


class CompanySearchSourceStatus(BaseModel):
    """企业搜索数据源状态"""
    name: str = Field(..., description="数据源名称")
    enabled: bool = Field(..., description="是否启用")
    available: bool = Field(..., description="是否可用（已配置密钥等）")
    priority: int = Field(..., description="优先级（数值越小优先级越高）")


# ============== 搜索会话模型 ==============

class SearchSessionCreate(BaseModel):
    """创建搜索会话请求"""
    keyword: str = Field(..., description="搜索关键词", min_length=2, max_length=100)


class SearchSessionCompany(BaseModel):
    """会话中的企业信息"""
    name: str = Field(..., description="规范化后的完整企业名称")
    aliases: List[str] = Field(default=[], description="别名列表")
    matched_name: Optional[str] = Field(None, description="原始搜索匹配到的名称")
    relevance_score: float = Field(default=0.0, description="相关度评分")
    completeness_score: float = Field(default=0.0, description="名称完整度评分")
    source: str = Field(default="", description="数据来源")
    source_url: Optional[str] = Field(None, description="详情页链接")
    is_researched: bool = Field(default=False, description="是否已调研")
    research_task_id: Optional[str] = Field(None, description="调研任务ID")


class ResearchHistoryItem(BaseModel):
    """调研历史项"""
    company_name: str = Field(..., description="企业名称")
    task_id: str = Field(..., description="调研任务ID")
    status: str = Field(..., description="调研状态: processing/completed/failed")
    started_at: datetime = Field(..., description="开始时间")
    completed_at: Optional[datetime] = Field(None, description="完成时间")
    report_summary: Optional[str] = Field(None, description="报告摘要")


class SearchSessionResponse(BaseModel):
    """搜索会话响应"""
    session_id: str = Field(..., description="会话ID")
    keyword: str = Field(..., description="搜索关键词")
    companies: List[SearchSessionCompany] = Field(default=[], description="搜索到的企业列表")
    researched_count: int = Field(default=0, description="已调研企业数量")
    research_history: List[ResearchHistoryItem] = Field(default=[], description="调研历史")
    created_at: datetime = Field(..., description="创建时间")
    last_active: datetime = Field(..., description="最后活跃时间")


class SessionResearchRequest(BaseModel):
    """在会话中发起调研请求"""
    company_name: str = Field(..., description="要调研的企业名称")
    deep_research: bool = Field(default=True, description="是否启用深度调研")
