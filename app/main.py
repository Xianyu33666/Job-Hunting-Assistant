"""
FastAPI应用入口
"""
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.company import router as company_router
from app.api.v1.comparison import router as comparison_router
from app.api.v1.documents import router as documents_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db import init_db, init_tables, close_db
from app.services.llm.factory import llm_factory
from app.services.sse_manager import sse_manager
from app.tools.storage.cache import cache_manager
from app.integrations import integration_manager

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("starting_up", app_name=settings.APP_NAME)
    
    # 初始化数据库
    import asyncio
    try:
        init_db()
        # 异步创建表（带超时）
        await asyncio.wait_for(init_tables(), timeout=15.0)
        logger.info("database_initialized", url=settings.DATABASE_URL.replace("://", "://***:***@"))
    except asyncio.TimeoutError:
        logger.error("database_initialization_timeout", message="数据库初始化超时")
        logger.warning("database_init_warning", message="数据库连接超时，应用将继续运行（部分功能可能不可用）")
    except Exception as e:
        logger.error("database_initialization_failed", error=str(e))
        # 数据库初始化失败不阻断启动（可能是第一次运行）
        logger.warning("database_init_warning", message="数据库初始化失败，应用将继续运行")
    
    # 初始化LLM工厂
    try:
        llm_factory.initialize()
        logger.info(
            "llm_factory_initialized",
            providers=llm_factory.get_available_providers()
        )
    except Exception as e:
        logger.error("llm_factory_initialization_failed", error=str(e))
        raise

    # 初始化代理池
    try:
        from app.tools.proxy_pool import init_proxy_pool_from_env
        init_proxy_pool_from_env()
    except Exception as e:
        logger.warning("proxy_pool_init_failed", error=str(e))
    
    # 初始化缓存
    try:
        await cache_manager.initialize()
        logger.info("redis_cache_initialized")

        # 服务启动时清除企业搜索相关缓存，确保使用最新代码逻辑
        try:
            # 只有在缓存管理器启用时才清除缓存
            if cache_manager._enabled and cache_manager._redis:
                # 清除所有以 jobhunt:search: 开头的缓存键
                pattern_keys = await cache_manager._redis.keys("jobhunt:search:*")
                if pattern_keys:
                    await cache_manager._redis.delete(*pattern_keys)
                    logger.info("redis_search_cache_cleared_on_startup", count=len(pattern_keys))

                # 清除所有以 jobhunt:task: 开头的缓存键
                task_keys = await cache_manager._redis.keys("jobhunt:task:*")
                if task_keys:
                    await cache_manager._redis.delete(*task_keys)
                    logger.info("redis_task_cache_cleared_on_startup", count=len(task_keys))

        except Exception as e:
            logger.warning("redis_cache_clear_failed", error=str(e))
            
    except Exception as e:
        logger.warning("cache_initialization_failed", error=str(e))
        # 缓存失败不阻断启动
    
    # 初始化所有第三方集成
    try:
        integration_status = await integration_manager.initialize_all()
        logger.info(
            "integrations_initialized",
            status=integration_status
        )
    except Exception as e:
        logger.error("integrations_initialization_failed", error=str(e))
        # 集成失败不阻断启动
    
    # 初始化SSE管理器
    try:
        await sse_manager.start()
        logger.info("sse_manager_started")
    except Exception as e:
        logger.error("sse_manager_initialization_failed", error=str(e))
    
    yield
    
    # 关闭时清理
    logger.info("shutting_down")
    close_db()
    await cache_manager.close()
    await integration_manager.close_all()
    await sse_manager.stop()


def create_app() -> FastAPI:
    """创建FastAPI应用"""
    
    # 配置日志
    configure_logging()
    
    # 创建应用
    app = FastAPI(
        title=settings.APP_NAME,
        description="帮助求职者全面了解目标企业的AI助手",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
    )
    
    # 配置CORS
    # 开发环境允许所有来源，生产环境从配置读取
    allow_origins = ["*"] if settings.is_development else getattr(settings, 'CORS_ORIGINS', ["http://localhost:3000"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由 (带 /api/v1 前缀)
    app.include_router(company_router, prefix="/api/v1")
    app.include_router(comparison_router, prefix="/api/v1")
    app.include_router(documents_router, prefix="/api/v1")
    
    # 根路由
    @app.get("/")
    async def root():
        return {
            "name": settings.APP_NAME,
            "version": "0.1.0",
            "docs": "/docs" if settings.is_development else None,
            "health": "/api/v1/health",
        }
    
    # 健康检查端点
    @app.get("/api/v1/health")
    async def health_check():
        """健康检查端点"""
        return {
            "status": "healthy",
            "version": "0.1.0",
            "timestamp": datetime.now().isoformat(),
            "environment": settings.APP_ENV,
        }
    
    return app


# 创建应用实例
app = create_app()

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower(),
    )
