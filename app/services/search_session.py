"""
搜索会话管理服务

功能：
1. 创建和管理搜索会话
2. 缓存搜索到的企业列表
3. 记录调研历史
4. 支持返回已搜索的企业列表重新选择
"""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.logging import get_logger
from app.services.company_search import CompanySearchService, CompanyInfo, get_company_search_service

logger = get_logger(__name__)


@dataclass
class ResearchRecord:
    """调研记录"""
    company_name: str
    task_id: str
    status: str  # processing, completed, failed
    started_at: datetime
    completed_at: Optional[datetime] = None
    report_summary: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


@dataclass
class SearchSession:
    """搜索会话"""
    session_id: str
    keyword: str
    searched_companies: List[Dict[str, Any]] = field(default_factory=list)
    research_history: List[ResearchRecord] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "session_id": self.session_id,
            "keyword": self.keyword,
            "companies": self.searched_companies,
            "researched_count": len([r for r in self.research_history if r.status == "completed"]),
            "research_history": [
                {
                    "company_name": r.company_name,
                    "task_id": r.task_id,
                    "status": r.status,
                    "started_at": r.started_at.isoformat(),
                    "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                    "report_summary": r.report_summary,
                }
                for r in self.research_history
            ],
            "created_at": self.created_at.isoformat(),
            "last_active": self.last_active.isoformat(),
        }
    
    def get_company_by_name(self, company_name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取企业信息"""
        for company in self.searched_companies:
            if company.get("name") == company_name:
                return company
            if company_name in company.get("aliases", []):
                return company
        return None
    
    def is_company_researched(self, company_name: str) -> bool:
        """检查企业是否已调研"""
        for record in self.research_history:
            if record.company_name == company_name and record.status == "completed":
                return True
        return False
    
    def get_research_task_id(self, company_name: str) -> Optional[str]:
        """获取企业的调研任务ID"""
        for record in self.research_history:
            if record.company_name == company_name:
                return record.task_id
        return None


class SearchSessionManager:
    """搜索会话管理器"""
    
    def __init__(
        self,
        session_ttl_minutes: int = 60,
        max_sessions: int = 1000,
        cleanup_interval_minutes: int = 10
    ):
        self.sessions: Dict[str, SearchSession] = {}
        self.session_ttl = timedelta(minutes=session_ttl_minutes)
        self.max_sessions = max_sessions
        self.cleanup_interval = timedelta(minutes=cleanup_interval_minutes)
        self.last_cleanup = datetime.utcnow()
        self._company_search_service: Optional[CompanySearchService] = None
        self._lock = asyncio.Lock()
    
    async def create_session(self, keyword: str) -> SearchSession:
        """
        创建新的搜索会话并执行搜索
        
        Args:
            keyword: 搜索关键词
            
        Returns:
            创建的会话
        """
        await self._maybe_cleanup()
        
        session_id = str(uuid4())
        
        # 执行搜索（使用单例，确保缓存一致性）
        logger.info("session_search_start", session_id=session_id, keyword=keyword)
        company_search_service = await get_company_search_service()
        search_result = await company_search_service.search(keyword, limit=10)
        
        # search() 返回的是字典，包含 companies 键，值已经是字典列表
        raw_companies = search_result.get("companies", [])
        
        # 标记调研状态
        companies = []
        for company_dict in raw_companies:
            company_dict["is_researched"] = False
            company_dict["research_task_id"] = None
            companies.append(company_dict)
        
        # 创建会话
        session = SearchSession(
            session_id=session_id,
            keyword=keyword,
            searched_companies=companies,
            created_at=datetime.utcnow(),
            last_active=datetime.utcnow(),
        )
        
        async with self._lock:
            self.sessions[session_id] = session
        
        logger.info(
            "session_created",
            session_id=session_id,
            keyword=keyword,
            companies_count=len(companies)
        )
        
        return session
    
    async def get_session(self, session_id: str) -> Optional[SearchSession]:
        """获取会话"""
        session = self.sessions.get(session_id)
        if session:
            session.last_active = datetime.utcnow()
        return session
    
    async def get_session_companies(self, session_id: str) -> List[Dict[str, Any]]:
        """获取会话中的企业列表"""
        session = await self.get_session(session_id)
        if not session:
            return []
        
        # 更新企业的调研状态
        for company in session.searched_companies:
            company_name = company.get("name", "")
            company["is_researched"] = session.is_company_researched(company_name)
            company["research_task_id"] = session.get_research_task_id(company_name)
        
        return session.searched_companies
    
    async def add_research_record(
        self,
        session_id: str,
        company_name: str,
        task_id: str,
        status: str = "processing"
    ) -> bool:
        """
        添加调研记录
        
        Args:
            session_id: 会话ID
            company_name: 企业名称
            task_id: 调研任务ID
            status: 状态
            
        Returns:
            是否成功
        """
        session = await self.get_session(session_id)
        if not session:
            return False
        
        # 检查是否已有该企业的记录
        for record in session.research_history:
            if record.company_name == company_name:
                # 更新现有记录
                record.task_id = task_id
                record.status = status
                record.started_at = datetime.utcnow()
                logger.info(
                    "research_record_updated",
                    session_id=session_id,
                    company_name=company_name,
                    task_id=task_id
                )
                return True
        
        # 添加新记录
        record = ResearchRecord(
            company_name=company_name,
            task_id=task_id,
            status=status,
            started_at=datetime.utcnow(),
        )
        session.research_history.append(record)
        
        # 更新企业列表中的状态
        for company in session.searched_companies:
            if company.get("name") == company_name:
                company["is_researched"] = False
                company["research_task_id"] = task_id
                break
        
        logger.info(
            "research_record_added",
            session_id=session_id,
            company_name=company_name,
            task_id=task_id
        )
        
        return True
    
    async def update_research_status(
        self,
        session_id: str,
        task_id: str,
        status: str,
        report_summary: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        更新调研状态
        
        Args:
            session_id: 会话ID
            task_id: 任务ID
            status: 新状态
            report_summary: 报告摘要
            result: 完整结果
            
        Returns:
            是否成功
        """
        session = await self.get_session(session_id)
        if not session:
            return False
        
        for record in session.research_history:
            if record.task_id == task_id:
                record.status = status
                record.report_summary = report_summary
                record.result = result
                if status in ("completed", "failed"):
                    record.completed_at = datetime.utcnow()
                
                # 更新企业列表中的状态
                for company in session.searched_companies:
                    if company.get("name") == record.company_name:
                        company["is_researched"] = (status == "completed")
                        break
                
                logger.info(
                    "research_status_updated",
                    session_id=session_id,
                    task_id=task_id,
                    status=status
                )
                return True
        
        return False
    
    async def get_research_history(self, session_id: str) -> List[Dict[str, Any]]:
        """获取调研历史"""
        session = await self.get_session(session_id)
        if not session:
            return []
        
        return [
            {
                "company_name": r.company_name,
                "task_id": r.task_id,
                "status": r.status,
                "started_at": r.started_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                "report_summary": r.report_summary,
            }
            for r in session.research_history
        ]
    
    async def get_research_result(
        self,
        session_id: str,
        company_name: str
    ) -> Optional[Dict[str, Any]]:
        """获取已调研企业的结果"""
        session = await self.get_session(session_id)
        if not session:
            return None
        
        for record in session.research_history:
            if record.company_name == company_name and record.status == "completed":
                return record.result
        
        return None
    
    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        async with self._lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
                logger.info("session_deleted", session_id=session_id)
                return True
        return False
    
    async def _maybe_cleanup(self):
        """可能执行清理"""
        now = datetime.utcnow()
        if now - self.last_cleanup < self.cleanup_interval:
            return
        
        await self._cleanup_expired_sessions()
        self.last_cleanup = now
    
    async def _cleanup_expired_sessions(self):
        """清理过期会话"""
        now = datetime.utcnow()
        expired_ids = []
        
        async with self._lock:
            for session_id, session in self.sessions.items():
                if now - session.last_active > self.session_ttl:
                    expired_ids.append(session_id)
            
            for session_id in expired_ids:
                del self.sessions[session_id]
        
        if expired_ids:
            logger.info(
                "sessions_cleaned_up",
                expired_count=len(expired_ids),
                remaining_count=len(self.sessions)
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total_companies = sum(
            len(s.searched_companies) for s in self.sessions.values()
        )
        total_researches = sum(
            len(s.research_history) for s in self.sessions.values()
        )
        completed_researches = sum(
            len([r for r in s.research_history if r.status == "completed"])
            for s in self.sessions.values()
        )
        
        return {
            "total_sessions": len(self.sessions),
            "total_companies_searched": total_companies,
            "total_researches": total_researches,
            "completed_researches": completed_researches,
            "session_ttl_minutes": self.session_ttl.total_seconds() / 60,
        }


# 全局实例
search_session_manager = SearchSessionManager()
