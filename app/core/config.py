"""
应用核心配置模块
"""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置类"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # 应用基础配置
    APP_NAME: str = "Job Hunting Assistant"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置（从环境变量读取，默认为 PostgreSQL）
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/jobhunt"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_CONNECT_TIMEOUT: int = 10  # 连接超时（秒）
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_DB: int = 0
    
    # ChromaDB配置
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    
    # OpenAI配置
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    
    # Anthropic配置
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-3-opus-20240229"
    
    # DeepSeek配置
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    
    # 阿里千问(Qwen)配置
    DASHSCOPE_API_KEY: Optional[str] = None
    QWEN_MODEL: str = "qwen-max"
    # 注意：使用 compatible-mode 端点才支持 OpenAI 兼容接口
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    
    # Ollama配置 (本地开源LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_ENABLED: bool = False
    OLLAMA_MODEL: str = "llama2"

    # Moonshot (月之暗面/Kimi) 配置
    MOONSHOT_API_KEY: Optional[str] = None
    MOONSHOT_MODEL: str = "moonshot-v1-8k"
    MOONSHOT_BASE_URL: str = "https://api.moonshot.cn/v1"

    # 智谱AI (GLM) 配置
    ZHIPU_API_KEY: Optional[str] = None
    ZHIPU_MODEL: str = "glm-4"
    ZHIPU_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4"

    # 搜索API配置
    TAVILY_API_KEY: Optional[str] = None
    SERPER_API_KEY: Optional[str] = None
    BRAVE_API_KEY: Optional[str] = None  # Brave Search MCP
    PERPLEXITY_API_KEY: Optional[str] = None  # Perplexity MCP
    EXA_API_KEY: Optional[str] = None  # Exa MCP

    # 文档/网页抓取 MCP
    FIRECRAWL_API_KEY: Optional[str] = None  # Firecrawl MCP

    # 百度千帆AI搜索配置
    QIANFAN_API_KEY: Optional[str] = None  # 百度千帆API Key（AppBuilder授权）
    QIANFAN_SEARCH_ENABLED: bool = True  # 是否启用百度千帆搜索
    
    # 企业信息查询API配置
    AICHA_API_KEY: Optional[str] = None  # 爱企查API密钥
    TIANYANCHA_API_KEY: Optional[str] = None  # 天眼查API密钥
    QCC_API_KEY: Optional[str] = None  # 企查查API密钥
    
    # 企业搜索缓存配置
    COMPANY_SEARCH_CACHE_TTL: int = 1800  # 缓存过期时间（秒），默认30分钟
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key-here"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # 限流配置
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # 缓存配置
    CACHE_TTL_SECONDS: int = 3600
    
    # Agent日志配置
    AGENT_LOG_RETENTION_DAYS: int = 30  # 日志保留天数
    AGENT_LOG_MAX_BYTES: int = 52428800  # 50MB
    AGENT_LOG_BACKUP_COUNT: int = 10  # 备份文件数量
    AGENT_LOG_DIR: str = "logs"  # 日志目录
    
    @property
    def agent_log_dir_path(self) -> "Path":
        """Agent日志目录路径"""
        from pathlib import Path
        return Path(self.AGENT_LOG_DIR)
    
    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.APP_ENV == "development"
    
    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.APP_ENV == "production"
    
    def get_available_llm_providers(self) -> List[str]:
        """获取可用的LLM提供商列表"""
        providers = []
        if self.OPENAI_API_KEY:
            providers.append("openai")
        if self.ANTHROPIC_API_KEY:
            providers.append("anthropic")
        if self.DEEPSEEK_API_KEY:
            providers.append("deepseek")
        if self.DASHSCOPE_API_KEY:
            providers.append("qwen")
        if self.OLLAMA_ENABLED:
            providers.append("ollama")
        return providers


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()
