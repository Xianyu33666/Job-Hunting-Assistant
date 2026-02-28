"""
数据库模块
PostgreSQL 数据库连接和模型 (支持异步)
"""
from app.db.models import (
    Base,
    Company,
    CompanyNews,
    CompanyReview,
    InterviewExperience,
    CompanySalary,
    CompanyRisk,
    Favorite,
    BrowsingHistory,
    init_db,
    init_tables,
    get_db,
    get_async_db,
    close_db,
)

__all__ = [
    "Base",
    "Company",
    "CompanyNews",
    "CompanyReview",
    "InterviewExperience",
    "CompanySalary",
    "CompanyRisk",
    "Favorite",
    "BrowsingHistory",
    "init_db",
    "init_tables",
    "get_db",
    "get_async_db",
    "close_db",
]
