#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Setup.py 自动化安装版本 - 无需交互
一键自动安装所有依赖和配置
"""

import subprocess
import sys
import os
from pathlib import Path

def run_setup_auto():
    """自动运行安装流程"""
    print("="*70)
    print("    Job Hunting Assistant - 自动安装脚本")
    print("="*70)
    print()
    
    # 1. 检查 Python
    print("[1/6] 检查 Python 环境...")
    result = subprocess.run([sys.executable, '--version'], capture_output=True, text=True)
    print(f"  ✓ {result.stdout.strip()}")
    
    # 2. 创建虚拟环境（可选）
    print("\n[2/6] 设置虚拟环境...")
    venv_path = Path('venv')
    if not venv_path.exists():
        print("  创建虚拟环境...")
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print("  ✓ 虚拟环境创建成功")
    else:
        print("  ✓ 虚拟环境已存在")
    
    # 3. 安装依赖
    print("\n[3/6] 安装项目依赖...")
    print("  这可能需要 3-10 分钟，请耐心等待...")
    print()
    
    pip_cmd = sys.executable if sys.platform == 'win32' else str(Path('venv/bin/python'))
    result = subprocess.run(
        [pip_cmd, '-m', 'pip', 'install', '-r', 'requirements.txt'],
        capture_output=False,
        text=True
    )
    
    if result.returncode == 0:
        print("\n  ✓ 依赖安装完成")
    else:
        print("\n  ✗ 依赖安装失败")
        return False
    
    # 4. 生成配置文件
    print("\n[4/6] 生成配置文件...")
    
    env_content = '''# Job Hunting Assistant - 自动生成的配置文件
# 请在安装后根据实际情况修改

# 应用配置
APP_NAME="Job Hunting Assistant"
DEBUG=false
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=8000

# 数据库配置（使用 SQLite 默认）
DATABASE_URL=sqlite:///./app.db

# OpenAI 配置（如需要，请取消注释并填写）
# OPENAI_API_KEY=your_openai_api_key_here
# OPENAI_BASE_URL=https://api.openai.com/v1
# OPENAI_MODEL=gpt-4

# SiliconFlow 配置（推荐）
# SILICONFLOW_API_KEY=your_siliconflow_api_key_here
# SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
# SILICONFLOW_MODEL=deepseek-ai/DeepSeek-V2.5

# ZhipuAI 配置
# ZHIPUAI_API_KEY=your_zhipuai_api_key_here

# Ollama 配置（本地模型）
# OLLAMA_BASE_URL=http://localhost:11434
# OLLAMA_MODEL=llama2

# 默认使用的 LLM
DEFAULT_LLM_PROVIDER=siliconflow

# 搜索引擎配置
# SERPAPI_API_KEY=your_serpapi_key_here
# BAIDU_API_KEY=your_baidu_key_here
# BAIDU_SECRET_KEY=your_baidu_secret_here

# Redis 配置（可选）
# REDIS_URL=redis://localhost:6379/0

# GPT-Researcher 配置
TAVILY_API_KEY=your_tavily_api_key_here
'''
    
    env_file = Path('.env')
    if not env_file.exists():
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print("  ✓ .env 配置文件已生成")
    else:
        print("  ⚠ .env 文件已存在，跳过")
    
    # 5. 创建必要目录
    print("\n[5/6] 创建项目目录...")
    dirs = ['logs', 'data', 'reports', 'uploads', 'temp']
    for d in dirs:
        Path(d).mkdir(exist_ok=True)
        print(f"  ✓ {d}/")
    
    # 6. 验证安装
    print("\n[6/6] 验证安装...")
    key_packages = ['fastapi', 'langchain', 'langgraph', 'sqlalchemy', 'pydantic']
    installed = 0
    
    for pkg in key_packages:
        try:
            __import__(pkg)
            installed += 1
            print(f"  ✓ {pkg}")
        except ImportError:
            print(f"  ✗ {pkg}")
    
    print()
    print("="*70)
    print("                    安装完成！")
    print("="*70)
    print()
    print(f"✅ 已安装 {installed}/{len(key_packages)} 个关键包")
    print()
    print("📋 下一步操作:")
    print()
    print("  1. 编辑 .env 文件，配置 API 密钥:")
    print("     - 配置 LLM API (OpenAI/SiliconFlow/ZhipuAI/Ollama)")
    print("     - 配置搜索引擎 API (可选)")
    print()
    print("  2. 启动应用:")
    if sys.platform == 'win32':
        print("     venv\\Scripts\\activate")
    else:
        print("     source venv/bin/activate")
    print("     python start.py")
    print()
    print("  3. 访问应用:")
    print("     http://localhost:8000")
    print("     http://localhost:8000/docs (API 文档)")
    print()
    print("="*70)
    
    return installed == len(key_packages)

if __name__ == '__main__':
    try:
        success = run_setup_auto()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n用户取消安装")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n安装出错: {e}")
        sys.exit(1)
