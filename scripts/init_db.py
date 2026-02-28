"""
PostgreSQL 数据库初始化脚本
用法: python scripts/init_db.py
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_database_if_not_exists():
    """如果数据库不存在则创建（需要超级用户权限）"""
    try:
        # 连接到默认的 postgres 数据库
        db_url = settings.DATABASE_URL
        # 提取数据库名称
        db_name = db_url.split('/')[-1].split('?')[0]
        
        # 连接到 postgres 系统数据库
        system_db_url = db_url.rsplit('/', 1)[0] + '/postgres'
        engine = create_engine(system_db_url)
        
        with engine.connect() as conn:
            conn.execution_options(isolation_level="AUTOCOMMIT")
            result = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": db_name}
            )
            exists = result.scalar()
            
            if not exists:
                conn.execute(text(f"CREATE DATABASE {db_name} ENCODING 'UTF8'"))
                logger.info(f"数据库 '{db_name}' 创建成功")
            else:
                logger.info(f"数据库 '{db_name}' 已存在")
                
        engine.dispose()
        return True
    except Exception as e:
        logger.error(f"创建数据库失败: {e}")
        logger.info("提示：请手动创建数据库：CREATE DATABASE jobhunt;")
        return False


def init_tables():
    """初始化数据库表结构"""
    try:
        engine = create_engine(settings.DATABASE_URL)
        
        # 读取 SQL 文件
        sql_file = project_root / "scripts" / "init_postgres.sql"
        with open(sql_file, "r", encoding="utf-8") as f:
            sql_content = f.read()
        
        # 执行 SQL
        with engine.connect() as conn:
            conn.execution_options(isolation_level="AUTOCOMMIT")
            
            # 分割 SQL 语句并执行
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            for statement in statements:
                try:
                    conn.execute(text(statement + ';'))
                except Exception as e:
                    if "already exists" in str(e).lower():
                        logger.debug(f"表或索引已存在，跳过: {statement[:50]}...")
                    else:
                        raise
            
            logger.info("数据库表结构初始化完成")
        
        engine.dispose()
        return True
    except Exception as e:
        logger.error(f"初始化表结构失败: {e}")
        return False


def main():
    """主函数"""
    logger.info("开始初始化 PostgreSQL 数据库...")
    logger.info(f"数据库连接: {settings.DATABASE_URL}")
    
    # 步骤1：创建数据库（如果不存在）
    if not create_database_if_not_exists():
        logger.error("数据库创建失败，请检查 PostgreSQL 是否运行，以及连接配置是否正确")
        return False
    
    # 步骤2：创建表结构
    if not init_tables():
        logger.error("表结构初始化失败")
        return False
    
    logger.info("数据库初始化完成！")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
