"""
优化的 MCP 服务器预设配置
去除与项目原生实现重复的服务，保留互补功能
"""
from typing import Any, Dict, List, Optional

from app.core.config import settings


# 优化的 MCP 服务器配置 - 去除重复功能
PRESET_SERVERS_OPTIMIZED = {
    # ==================== 免费开源服务（推荐启用）====================
    
    "filesystem": {
        "name": "filesystem",
        "description": "文件系统操作 - 沙箱化文件读写",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem"],
        "env": {},
        "tools": ["read_file", "write_file", "list_directory", "search_files"],
        "category": "free",
        "recommendation": "推荐 - 提供安全的文件操作沙箱"
    },
    "git": {
        "name": "git",
        "description": "Git 仓库分析 - 分析企业开源项目",
        "command": "uvx",
        "args": ["mcp-server-git"],
        "env": {},
        "tools": ["git_status", "git_log", "git_diff", "git_read_file"],
        "category": "free",
        "recommendation": "推荐 - 分析企业技术开源活跃度"
    },
    "memory": {
        "name": "memory",
        "description": "知识图谱记忆 - 企业关联关系存储",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory"],
        "env": {},
        "tools": ["read_graph", "search_nodes", "open_nodes"],
        "category": "free",
        "recommendation": "推荐 - 存储企业关联关系图谱"
    },
    "sequential-thinking": {
        "name": "sequential-thinking",
        "description": "顺序思考工具 - 结构化分析推理",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"],
        "env": {},
        "tools": ["sequentialthinking"],
        "category": "free",
        "recommendation": "可选 - 与 LangGraph 工作流部分重复"
    },
    "time": {
        "name": "time",
        "description": "时间和时区转换 - 面试安排",
        "command": "uvx",
        "args": ["mcp-server-time"],
        "env": {},
        "tools": ["get_current_time", "convert_time"],
        "category": "free",
        "recommendation": "推荐 - 面试跨时区时间转换"
    },
    "sqlite": {
        "name": "sqlite",
        "description": "SQLite 本地数据库 - 轻量级数据存储",
        "command": "uvx",
        "args": ["mcp-server-sqlite"],
        "env": {},
        "tools": ["read_query", "write_query", "create_table", "list_tables"],
        "category": "free",
        "recommendation": "推荐 - 本地报告数据缓存"
    },
    
    # ==================== 文档生成 MCP（功能增强）====================
    
    "mcp-md-pdf": {
        "name": "mcp-md-pdf",
        "description": "Markdown 转 PDF/Word - 增强报告生成",
        "command": "npx",
        "args": ["-y", "sham-devs/mcp-md-pdf"],
        "env": {},
        "tools": ["convert_markdown_to_pdf", "convert_markdown_to_word"],
        "category": "free",
        "recommendation": "推荐 - 比原生 PDF 生成功能更丰富"
    },
    "markdown2pdf": {
        "name": "markdown2pdf",
        "description": "Markdown 转 PDF (简化版)",
        "command": "npx",
        "args": ["-y", "@99xio/markdown2pdf-mcp"],
        "env": {},
        "tools": ["convert_to_pdf"],
        "category": "free",
        "recommendation": "备选 - 如果 mcp-md-pdf 安装失败"
    },
    
    # ==================== 可选服务（按需启用）====================
    
    "fetch": {
        "name": "fetch",
        "description": "网页内容获取 - 简单页面抓取",
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "env": {},
        "tools": ["fetch_url", "fetch_html"],
        "category": "optional",
        "recommendation": "可选 - 与原生 browser_use 部分重复，适合简单抓取"
    },
    "playwright": {
        "name": "playwright",
        "description": "Playwright 浏览器自动化",
        "command": "npx",
        "args": ["@playwright/mcp@latest"],
        "env": {},
        "tools": ["browser_navigate", "browser_click", "browser_fill_form", "browser_evaluate", "browser_snapshot"],
        "category": "optional",
        "recommendation": "可选 - 与原生 browser_use 部分重复"
    },
    "puppeteer": {
        "name": "puppeteer",
        "description": "Puppeteer 浏览器自动化",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-puppeteer"],
        "env": {},
        "tools": ["puppeteer_navigate", "puppeteer_click", "puppeteer_screenshot", "puppeteer_evaluate"],
        "category": "optional",
        "recommendation": "可选 - 与原生 browser_use 部分重复"
    },
    "postgres": {
        "name": "postgres",
        "description": "PostgreSQL 数据库",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-postgres"],
        "env": {},
        "tools": ["query", "list_tables", "describe_table"],
        "category": "optional",
        "recommendation": "可选 - 项目已使用 SQLAlchemy ORM"
    },
    "weather": {
        "name": "weather",
        "description": "天气与地域信息 - 面试差旅规划",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-weather"],
        "env": {},
        "tools": ["get_current_weather", "get_weather_forecast"],
        "category": "optional",
        "recommendation": "可选 - 面试差旅天气查询"
    },
    
    # ==================== 搜索服务（作为备用）====================
    # 注意：这些服务与项目原生 search_aggregator 功能重复
    # 仅在原生搜索失败时作为备用方案启用
    
    "brave-search": {
        "name": "brave-search",
        "description": "Brave 搜索 - 原生搜索失败时备用",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-brave-search"],
        "env": {
            "BRAVE_API_KEY": settings.BRAVE_API_KEY or ""
        },
        "tools": ["brave_web_search", "brave_local_search"],
        "category": "search-fallback",
        "recommendation": "备用 - 与原生 search_aggregator 重复，仅当原生失败时使用"
    },
    "tavily": {
        "name": "tavily",
        "description": "Tavily 搜索与抽取 - 原生搜索失败时备用",
        "command": "npx",
        "args": ["-y", "@tavily/mcp"],
        "env": {
            "TAVILY_API_KEY": settings.TAVILY_API_KEY or ""
        },
        "tools": ["tavily_search", "tavily_extract", "tavily_crawl", "tavily_map"],
        "category": "search-fallback",
        "recommendation": "备用 - 与原生 search_aggregator 重复"
    },
    
    # ==================== 商业服务（需要 API Key）====================
    
    "serper": {
        "name": "serper",
        "description": "Serper Google 搜索",
        "command": "uvx",
        "args": ["serper-mcp-server"],
        "env": {
            "SERPER_API_KEY": settings.SERPER_API_KEY or ""
        },
        "tools": [
            "google_search",
            "google_search_news",
            "google_search_places",
            "google_search_reviews",
            "webpage_scrape"
        ],
        "category": "commercial",
        "recommendation": "商业 - 与原生搜索重复，有免费额度"
    },
    "exa": {
        "name": "exa",
        "description": "Exa 语义与企业研究",
        "command": "npx",
        "args": ["-y", "exa-mcp-server"],
        "env": {
            "EXA_API_KEY": settings.EXA_API_KEY or ""
        },
        "tools": ["web_search_exa", "company_research_exa", "people_search_exa", "get_code_context_exa"],
        "category": "commercial",
        "recommendation": "商业 - company_research_exa 与原生功能互补"
    },
    "firecrawl": {
        "name": "firecrawl",
        "description": "Firecrawl 网页抓取与 Markdown",
        "command": "npx",
        "args": ["-y", "firecrawl-mcp"],
        "env": {
            "FIRECRAWL_API_KEY": settings.FIRECRAWL_API_KEY or ""
        },
        "tools": [
            "firecrawl_scrape",
            "firecrawl_map",
            "firecrawl_search",
            "firecrawl_crawl",
            "firecrawl_extract"
        ],
        "category": "commercial",
        "recommendation": "商业 - 与原生 browser_use 部分重复，但 Markdown 输出更好"
    },
    "perplexity": {
        "name": "perplexity",
        "description": "Perplexity AI 摘要与推理",
        "command": "npx",
        "args": ["-y", "@perplexity-ai/mcp-server"],
        "env": {
            "PERPLEXITY_API_KEY": settings.PERPLEXITY_API_KEY or ""
        },
        "tools": ["perplexity_search", "perplexity_ask", "perplexity_research", "perplexity_reason"],
        "category": "commercial",
        "recommendation": "商业 - 可作为 LLM 补充"
    },
}


# ==================== 推荐配置方案 ====================

# 完全免费方案（0 成本，无 API Key）
JOB_HUNTING_FREE = [
    "filesystem",
    "git",
    "memory",
    "time",
    "sqlite",
    "mcp-md-pdf",      # 文档生成增强
]

# 最优混合方案（推荐）
JOB_HUNTING_RECOMMENDED = [
    # 免费核心服务
    "filesystem",
    "git",
    "memory",
    "time",
    "sqlite",
    "mcp-md-pdf",
    
    # 免费可选
    "fetch",           # 简单网页抓取
    "weather",         # 面试差旅天气
]

# 备用方案（当原生搜索失败时启用）
JOB_HUNTING_WITH_FALLBACK = JOB_HUNTING_RECOMMENDED + [
    "brave-search",    # 搜索备用（有免费额度）
    "exa",             # 企业研究（有免费额度）
]

# 完整商业方案（需要 API Key）
JOB_HUNTING_ENTERPRISE = JOB_HUNTING_WITH_FALLBACK + [
    "tavily",
    "serper",
    "firecrawl",
    "perplexity",
]


# ==================== 函数工具 ====================

def get_preset_servers() -> Dict[str, Dict[str, Any]]:
    """获取所有预设服务器"""
    return PRESET_SERVERS_OPTIMIZED


def get_preset_server(name: str) -> Optional[Dict[str, Any]]:
    """获取特定预设服务器"""
    return PRESET_SERVERS_OPTIMIZED.get(name)


def list_preset_servers(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    列出预设服务器
    
    Args:
        category: 按类别筛选 (free, optional, search-fallback, commercial)
    """
    servers = []
    for key, config in PRESET_SERVERS_OPTIMIZED.items():
        if category and config.get("category") != category:
            continue
        servers.append({
            "name": key,
            "description": config["description"],
            "category": config.get("category", "unknown"),
            "tools_count": len(config["tools"]),
            "recommendation": config.get("recommendation", ""),
        })
    return servers


def get_servers_by_category(category: str) -> List[str]:
    """获取特定类别的服务器名称列表"""
    return [
        key for key, config in PRESET_SERVERS_OPTIMIZED.items()
        if config.get("category") == category
    ]


def print_recommendations():
    """打印推荐配置说明"""
    print("=" * 60)
    print("MCP 服务器推荐配置")
    print("=" * 60)
    
    categories = {
        "free": "🟢 免费开源服务（强烈推荐）",
        "optional": "🟡 可选服务（按需启用）",
        "search-fallback": "🟠 搜索备用（与原生重复，备用）",
        "commercial": "🔵 商业服务（需要 API Key）",
    }
    
    for category, title in categories.items():
        servers = list_preset_servers(category)
        if servers:
            print(f"\n{title}")
            print("-" * 60)
            for s in servers:
                print(f"  • {s['name']}: {s['description']}")
                print(f"    建议: {s['recommendation']}")


# 如果直接运行此文件，打印推荐
if __name__ == "__main__":
    print_recommendations()
