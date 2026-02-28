"""
SQLAlchemy 数据库模型定义
PostgreSQL 数据库表结构 (支持异步)
"""
from datetime import datetime
from typing import Optional, List, AsyncGenerator

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, 
    CheckConstraint, event
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

Base = declarative_base()


class Company(Base):
    """企业基本信息表"""
    __tablename__ = "companies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    unified_code = Column(String(50), unique=True, index=True)  # 统一社会信用代码
    legal_person = Column(String(100))  # 法定代表人
    registered_capital = Column(String(100))  # 注册资本
    status = Column(String(50), default="存续", index=True)  # 经营状态
    address = Column(Text)  # 地址
    company_type = Column(String(100))  # 企业类型
    industry = Column(String(100))  # 所属行业
    establishment_date = Column(DateTime)  # 成立日期
    overall_score = Column(Integer)  # 综合评分 (0-100)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_crawled_at = Column(DateTime)  # 最后爬取时间
    
    # 关联关系
    news = relationship("CompanyNews", back_populates="company", cascade="all, delete-orphan")
    reviews = relationship("CompanyReview", back_populates="company", cascade="all, delete-orphan")
    interviews = relationship("InterviewExperience", back_populates="company", cascade="all, delete-orphan")
    salaries = relationship("CompanySalary", back_populates="company", cascade="all, delete-orphan")
    risks = relationship("CompanyRisk", back_populates="company", cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="check_score_range"),
    )


class CompanyNews(Base):
    """企业新闻表"""
    __tablename__ = "company_news"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    source = Column(String(100))  # 新闻来源
    sentiment = Column(String(20))  # 情感分析: positive/negative/neutral
    url = Column(Text)
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="news")
    
    __table_args__ = (
        CheckConstraint("sentiment IN ('positive', 'negative', 'neutral')", name="check_sentiment"),
    )


class CompanyReview(Base):
    """企业评价表"""
    __tablename__ = "company_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    platform = Column(String(100))  # 来源平台（脉脉、看准网等）
    rating = Column(Integer)  # 评分 1-5
    content = Column(Text)
    position = Column(String(200))  # 职位
    location = Column(String(200))  # 地点
    helpful_count = Column(Integer, default=0)  # 有用数
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="reviews")
    
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="check_rating_range"),
    )


class InterviewExperience(Base):
    """面试经验表"""
    __tablename__ = "interview_experiences"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    platform = Column(String(100))
    position = Column(String(200))
    interview_process = Column(Text)  # 面试流程
    interview_questions = Column(Text)  # 面试问题
    difficulty = Column(String(50))  # 难度：简单/中等/困难
    result = Column(String(50))  # 面试结果
    helpful_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="interviews")


class CompanySalary(Base):
    """薪资信息表"""
    __tablename__ = "company_salaries"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    position = Column(String(200))
    salary_min = Column(Integer)  # 最低薪资（月薪，单位：元）
    salary_max = Column(Integer)  # 最高薪资（月薪，单位：元）
    location = Column(String(200))
    source = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="salaries")
    
    @property
    def display_range(self) -> str:
        """格式化显示薪资范围"""
        if self.salary_min and self.salary_max:
            return f"{self.salary_min//1000}K-{self.salary_max//1000}K"
        elif self.salary_min:
            return f"{self.salary_min//1000}K+"
        elif self.salary_max:
            return f"≤{self.salary_max//1000}K"
        return "薪资面议"


class CompanyRisk(Base):
    """风险信息表"""
    __tablename__ = "company_risks"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    risk_type = Column(String(100))  # 风险类型
    severity = Column(String(20))  # 严重程度: low/medium/high
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="risks")
    
    __table_args__ = (
        CheckConstraint("severity IN ('low', 'medium', 'high')", name="check_severity"),
    )


class Favorite(Base):
    """收藏表"""
    __tablename__ = "favorites"
    
    id = Column(Integer, primary_key=True, index=True)
    fingerprint = Column(String(100), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company")
    
    __table_args__ = (
        # 确保同一个用户不能重复收藏同一企业
        {'sqlite_autoincrement': True},
    )


class BrowsingHistory(Base):
    """浏览历史表"""
    __tablename__ = "browsing_history"
    
    id = Column(Integer, primary_key=True, index=True)
    fingerprint = Column(String(100), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    viewed_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    company = relationship("Company")


# 数据库引擎和会话
engine = None
async_engine = None
SessionLocal = None
AsyncSessionLocal = None


def _convert_to_async_url(url: str) -> str:
    """将同步数据库URL转换为异步URL"""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url


def init_db():
    """初始化数据库连接（同步 + 异步）"""
    global engine, async_engine, SessionLocal, AsyncSessionLocal
    
    try:
        # 同步引擎（用于表创建和管理）
        if settings.DATABASE_URL.startswith("sqlite"):
            engine = None  # SQLite 使用异步引擎
        else:
            engine = None  # 生产环境不使用同步引擎
        
        # 异步引擎（主要使用）
        async_url = _convert_to_async_url(settings.DATABASE_URL)
        
        # 引擎配置
        engine_kwargs = {
            "pool_size": settings.DATABASE_POOL_SIZE,
            "max_overflow": settings.DATABASE_MAX_OVERFLOW,
            "pool_pre_ping": True,
            "echo": settings.is_development and settings.LOG_LEVEL == "DEBUG",
            "connect_args": {
                "timeout": settings.DATABASE_CONNECT_TIMEOUT,
            }
        }
        
        # SQLite 特殊处理
        if async_url.startswith("sqlite"):
            engine_kwargs.pop("pool_size", None)
            engine_kwargs.pop("max_overflow", None)
            engine_kwargs["connect_args"] = {"check_same_thread": False}
        
        async_engine = create_async_engine(async_url, **engine_kwargs)
        
        AsyncSessionLocal = async_sessionmaker(
            async_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        logger.info("异步数据库连接初始化成功")
        return True
    except Exception as e:
        logger.error(f"数据库连接初始化失败: {e}")
        return False


async def init_tables():
    """异步创建数据库表"""
    if not async_engine:
        logger.warning("数据库引擎未初始化，跳过表创建")
        return
    
    import asyncio
    try:
        # 使用超时防止卡住
        async with async_engine.begin() as conn:
            await asyncio.wait_for(
                conn.run_sync(Base.metadata.create_all),
                timeout=10.0  # 10秒超时
            )
        logger.info("数据库表创建成功")
    except asyncio.TimeoutError:
        logger.error("数据库表创建超时，可能是数据库连接问题")
        raise RuntimeError("数据库表创建超时，请检查数据库连接配置")
    except Exception as e:
        logger.error(f"数据库表创建失败: {e}")
        raise


def get_db():
    """获取同步数据库会话（用于依赖注入）- 保留向后兼容"""
    raise NotImplementedError("请使用 get_async_db() 获取异步会话")


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库会话（用于依赖注入）"""
    if AsyncSessionLocal is None:
        raise RuntimeError("数据库未初始化，请先调用 init_db()")
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def close_db():
    """关闭数据库连接"""
    global engine, async_engine, SessionLocal, AsyncSessionLocal
    
    if async_engine:
        await async_engine.dispose()
        async_engine = None
    
    engine = None
    SessionLocal = None
    AsyncSessionLocal = None
    logger.info("数据库连接已关闭")
