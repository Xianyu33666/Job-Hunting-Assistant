#!/usr/bin/env python3
"""
Job Hunting Assistant - 智能安装配置脚本
自动检测环境并配置必要的设置
"""
import os
import sys
import subprocess
from pathlib import Path


def print_header(text):
    """打印标题"""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def check_python_version():
    """检查 Python 版本"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 版本过低，需要 3.9 或更高版本")
        return False
    print(f"✅ Python 版本: {version.major}.{version.minor}.{version.micro}")
    return True


def check_env_file():
    """检查环境变量文件"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        print("⚠️  未找到 .env 文件，将从 .env.example 创建")
        env_file.write_text(env_example.read_text())
        print("✅ 已创建 .env 文件，请编辑它配置您的 API 密钥")
    elif env_file.exists():
        print("✅ .env 文件已存在")
    else:
        print("⚠️  未找到 .env 或 .env.example 文件")
        return False
    return True


def install_dependencies():
    """安装依赖"""
    print_header("安装依赖")
    
    requirements = Path("requirements.txt")
    if not requirements.exists():
        print("❌ 未找到 requirements.txt")
        return False
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ 依赖安装完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        return False


def check_llm_config():
    """检查 LLM 配置"""
    print_header("检查 LLM 配置")
    
    from app.core.config import settings
    
    providers = settings.get_available_llm_providers()
    
    if not providers:
        print("⚠️  警告: 未配置任何 LLM API 密钥")
        print("   请编辑 .env 文件，配置以下至少一个 API 密钥:")
        print("   - OPENAI_API_KEY (推荐)")
        print("   - ANTHROPIC_API_KEY")
        print("   - DEEPSEEK_API_KEY")
        print("   - DASHSCOPE_API_KEY (阿里千问)")
        print("\n   应用可以使用 Mock 模式运行，但功能受限")
    else:
        print(f"✅ 已配置的 LLM 提供商: {', '.join(providers)}")
    
    return True


def check_search_config():
    """检查搜索配置"""
    print_header("检查搜索配置")
    
    from app.core.config import settings
    
    search_apis = []
    if settings.TAVILY_API_KEY:
        search_apis.append("Tavily")
    if settings.SERPER_API_KEY:
        search_apis.append("Serper")
    if settings.QIANFAN_API_KEY:
        search_apis.append("百度千帆")
    
    if search_apis:
        print(f"✅ 已配置的搜索 API: {', '.join(search_apis)}")
    else:
        print("⚠️  警告: 未配置任何搜索 API")
        print("   建议配置以下至少一个搜索 API:")
        print("   - TAVILY_API_KEY (推荐)")
        print("   - SERPER_API_KEY")
        print("   - QIANFAN_API_KEY (百度千帆)")
    
    return True


def main():
    """主函数"""
    print_header("Job Hunting Assistant - 安装配置")
    
    # 检查 Python 版本
    if not check_python_version():
        sys.exit(1)
    
    # 检查环境文件
    check_env_file()
    
    # 询问是否安装依赖
    print("\n是否安装依赖? (y/n): ", end="")
    response = input().strip().lower()
    if response in ('y', 'yes', '是'):
        if not install_dependencies():
            print("⚠️  依赖安装出现问题，但将继续检查配置")
    
    # 检查配置
    try:
        check_llm_config()
        check_search_config()
    except Exception as e:
        print(f"⚠️  配置检查出错: {e}")
        print("   这可能是因为依赖未安装")
    
    print_header("安装配置完成")
    print("\n启动应用:")
    print("  1. 后端: python -m app.main 或 uvicorn app.main:app --reload")
    print("  2. 前端: cd frontend && npm install && npm run dev")
    print("  3. CLI: python cli.py")
    print("\n访问:")
    print("  - 后端 API: http://localhost:8000")
    print("  - API 文档: http://localhost:8000/docs")
    print("  - 前端界面: http://localhost:3000")
    print()


if __name__ == "__main__":
    main()
