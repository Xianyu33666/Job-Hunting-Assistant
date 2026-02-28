#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 打包脚本
使用 PyInstaller 将项目打包成独立可执行文件
支持 Windows 和 Linux 平台

打包后用户无需安装 Python 即可运行
"""

import os
import sys
import shutil
import subprocess
import platform
from pathlib import Path

# 项目配置
PROJECT_NAME = "Job Hunting Assistant"
PROJECT_VERSION = "1.0.0"
MIN_PYTHON_VERSION = (3, 9)

# 打包输出目录
DIST_DIR = Path("dist")
BUILD_DIR = Path("build")
SPEC_DIR = Path("spec")

# 需要包含的数据文件
DATA_FILES = [
    ("app/", "app"),
    ("examples/", "examples"),
    ("docs/", "docs"),
    (".env.example", "."),
]

# 需要包含的隐藏导入
HIDDEN_IMPORTS = [
    "fastapi",
    "uvicorn",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "pydantic",
    "pydantic.deprecated",
    "langchain",
    "langchain_community",
    "langchain_openai",
    "langchain_anthropic",
    "langgraph",
    "sqlalchemy",
    "sqlalchemy.ext.asyncio",
    "asyncpg",
    "redis",
    "chromadb",
    "jinja2",
    "markupsafe",
    "docling",
    "browser_use",
    "gpt_researcher",
    "tavily",
    "markitdown",
    "structlog",
]

# 需要排除的模块（减小体积）
EXCLUDES = [
    "matplotlib",
    "numpy",
    "pandas",
    "PIL",
    "tkinter",
    "PyQt5",
    "PyQt6",
    "PySide2",
    "PySide6",
    "wx",
    "pygame",
    "scipy",
    "sklearn",
    "tensorflow",
    "torch",
    "pytest",
    "black",
    "flake8",
    "mypy",
    "isort",
    "coverage",
    "sphinx",
]


def print_header(text: str):
    """打印标题"""
    print(f"\n{'='*60}")
    print(f"{text.center(60)}")
    print(f"{'='*60}\n")


def print_success(text: str):
    """打印成功信息"""
    print(f"✓ {text}")


def print_error(text: str):
    """打印错误信息"""
    print(f"✗ {text}")


def print_info(text: str):
    """打印信息"""
    print(f"ℹ {text}")


def check_pyinstaller():
    """检查 PyInstaller 是否安装"""
    try:
        import PyInstaller
        print_success("PyInstaller 已安装")
        return True
    except ImportError:
        print_error("PyInstaller 未安装")
        return False


def install_pyinstaller():
    """安装 PyInstaller"""
    print_info("正在安装 PyInstaller...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "pyinstaller"],
            check=True,
            capture_output=True
        )
        print_success("PyInstaller 安装成功")
        return True
    except Exception as e:
        print_error(f"安装失败: {e}")
        return False


def create_entry_script():
    """创建入口脚本"""
    entry_script = Path("run_app.py")
    
    content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 打包版本入口
"""
import os
import sys
import subprocess
from pathlib import Path

def main():
    """主函数"""
    # 获取可执行文件所在目录
    if getattr(sys, 'frozen', False):
        # 打包后的环境
        base_dir = Path(sys.executable).parent
    else:
        # 开发环境
        base_dir = Path(__file__).parent
    
    # 设置环境变量
    os.environ['PYTHONPATH'] = str(base_dir)
    os.environ['APP_BUNDLE'] = 'true'
    
    # 检查 .env 文件
    env_file = base_dir / '.env'
    if not env_file.exists():
        example_env = base_dir / '.env.example'
        if example_env.exists():
            print("首次运行，正在创建配置文件...")
            import shutil
            shutil.copy(example_env, env_file)
            print(f"请编辑 {env_file} 文件，配置您的 API Keys")
            print("然后重新运行此程序")
            input("按 Enter 键退出...")
            return
    
    # 启动应用
    try:
        from app.main import app
        import uvicorn
        
        print("="*60)
        print("Job Hunting Assistant")
        print("="*60)
        print("\n启动服务...")
        print("访问地址: http://localhost:8000")
        print("API 文档: http://localhost:8000/docs")
        print("\n按 Ctrl+C 停止服务\n")
        
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
    except Exception as e:
        print(f"启动失败: {e}")
        input("按 Enter 键退出...")

if __name__ == "__main__":
    main()
'''
    
    with open(entry_script, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"创建入口脚本: {entry_script}")
    return entry_script


def create_hook_file():
    """创建 PyInstaller hook 文件"""
    hook_dir = Path("hooks")
    hook_dir.mkdir(exist_ok=True)
    
    hook_file = hook_dir / "hook-app.py"
    
    content = '''
from PyInstaller.utils.hooks import collect_all, collect_submodules

# 收集所有必要的子模块
datas = []
binaries = []
hiddenimports = []

# FastAPI/Uvicorn
hiddenimports += [
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
]

# SQLAlchemy
hiddenimports += [
    'sqlalchemy.ext.asyncio',
    'sqlalchemy.dialects.postgresql',
    'sqlalchemy.dialects.sqlite',
]

# LangChain
hiddenimports += [
    'langchain_community',
    'langchain_openai',
    'langchain_anthropic',
]

# 收集数据文件
try:
    tmp_ret = collect_all('fastapi')
    datas += tmp_ret[0]
    binaries += tmp_ret[1]
    hiddenimports += tmp_ret[2]
except:
    pass
'''
    
    with open(hook_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"创建 hook 文件: {hook_file}")
    return hook_dir


def build_executable():
    """构建可执行文件"""
    print_header("开始构建可执行文件")
    
    # 创建输出目录
    DIST_DIR.mkdir(exist_ok=True)
    BUILD_DIR.mkdir(exist_ok=True)
    SPEC_DIR.mkdir(exist_ok=True)
    
    # 确定平台特定的选项
    is_windows = platform.system() == 'Windows'
    
    # 构建 PyInstaller 命令
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", f"JobHuntingAssistant",
        "--onefile",  # 打包成单个文件
        "--windowed" if is_windows else "--console",
        "--distpath", str(DIST_DIR),
        "--workpath", str(BUILD_DIR),
        "--specpath", str(SPEC_DIR),
        "--add-data", f"app{os.pathsep}app",
        "--add-data", f"examples{os.pathsep}examples",
        "--add-data", f"docs{os.pathsep}docs",
        "--add-data", f".env.example{os.pathsep}.",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "uvicorn.lifespan.on",
        "--hidden-import", "sqlalchemy.ext.asyncio",
        "--hidden-import", "sqlalchemy.dialects.postgresql",
        "--hidden-import", "sqlalchemy.dialects.sqlite",
        "--hidden-import", "langchain_community",
        "--hidden-import", "langchain_openai",
        "--hidden-import", "langchain_anthropic",
        "--hidden-import", "asyncpg",
        "--hidden-import", "redis",
    ]
    
    # 添加排除的模块
    for exclude in EXCLUDES:
        cmd.extend(["--exclude-module", exclude])
    
    # 添加入口脚本
    cmd.append("run_app.py")
    
    print_info("执行命令:")
    print(" ".join(cmd))
    print()
    
    # 执行构建
    try:
        result = subprocess.run(cmd, capture_output=False, text=True)
        if result.returncode == 0:
            print_success("构建成功！")
            return True
        else:
            print_error(f"构建失败，返回码: {result.returncode}")
            return False
    except Exception as e:
        print_error(f"构建过程出错: {e}")
        return False


def create_launcher_scripts():
    """创建启动脚本"""
    is_windows = platform.system() == 'Windows'
    
    if is_windows:
        # Windows bat 脚本
        launcher = DIST_DIR / "启动服务.bat"
        content = '''@echo off
chcp 65001 > nul
title Job Hunting Assistant
echo.
echo ========================================
echo   Job Hunting Assistant
echo ========================================
echo.
echo 正在启动服务...
echo.
JobHuntingAssistant.exe
echo.
echo 服务已停止
echo 按任意键退出...
pause > nul
'''
        with open(launcher, 'w', encoding='utf-8') as f:
            f.write(content)
    else:
        # Linux/Mac shell 脚本
        launcher = DIST_DIR / "start.sh"
        content = '''#!/bin/bash
echo "========================================"
echo "  Job Hunting Assistant"
echo "========================================"
echo ""
echo "正在启动服务..."
echo ""
./JobHuntingAssistant
echo ""
echo "服务已停止"
read -p "按 Enter 键退出..."
'''
        with open(launcher, 'w', encoding='utf-8') as f:
            f.write(content)
        os.chmod(launcher, 0o755)
    
    print_success(f"创建启动脚本: {launcher}")


def create_distribution_package():
    """创建分发包"""
    print_header("创建分发包")
    
    # 复制必要文件到 dist 目录
    files_to_copy = [
        "requirements.txt",
        "README.md",
        "DEPLOY.md",
        "QUICKSTART.md",
        ".env.example",
    ]
    
    for file in files_to_copy:
        src = Path(file)
        if src.exists():
            dst = DIST_DIR / file
            shutil.copy2(src, dst)
            print_success(f"复制: {file}")
    
    # 创建目录
    dirs_to_create = ["logs", "data", "reports", "uploads", "temp"]
    for dir_name in dirs_to_create:
        dir_path = DIST_DIR / dir_name
        dir_path.mkdir(exist_ok=True)
        print_success(f"创建目录: {dir_name}")
    
    # 创建启动脚本
    create_launcher_scripts()
    
    # 创建 README.txt
    readme_txt = DIST_DIR / "README.txt"
    content = f'''Job Hunting Assistant v{PROJECT_VERSION}
{'='*50}

快速开始
--------
1. Windows 用户：双击 "启动服务.bat"
2. Linux/Mac 用户：运行 ./start.sh

首次使用
--------
1. 程序会自动创建 .env 配置文件
2. 编辑 .env 文件，填入您的 API Keys
3. 重新启动程序

访问地址
--------
API 服务: http://localhost:8000
API 文档: http://localhost:8000/docs

配置说明
--------
请编辑 .env 文件配置以下项目：
- 至少一个 LLM API (OpenAI/DeepSeek/Claude)
- 至少一个搜索引擎 (Tavily/Serper)
- 数据库配置 (可选，默认使用 SQLite)

需要帮助？
--------
查看 DEPLOY.md 获取详细部署文档
查看 QUICKSTART.md 获取快速上手指南

系统要求
--------
- Windows 10/11, Linux, macOS
- 4GB+ 内存
- 无需安装 Python
'''
    
    with open(readme_txt, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"创建说明文件: {readme_txt}")


def create_archive():
    """创建压缩包"""
    print_header("创建压缩包")
    
    platform_name = platform.system().lower()
    archive_name = f"JobHuntingAssistant-v{PROJECT_VERSION}-{platform_name}"
    
    # 创建 zip 压缩包
    try:
        shutil.make_archive(
            archive_name,
            'zip',
            root_dir=str(DIST_DIR),
            base_dir='.'
        )
        print_success(f"创建压缩包: {archive_name}.zip")
        
        # 显示文件大小
        archive_path = Path(f"{archive_name}.zip")
        size_mb = archive_path.stat().st_size / (1024 * 1024)
        print_info(f"文件大小: {size_mb:.1f} MB")
        
    except Exception as e:
        print_error(f"创建压缩包失败: {e}")


def clean_build():
    """清理构建文件"""
    print_header("清理构建文件")
    
    dirs_to_remove = [BUILD_DIR, SPEC_DIR]
    for dir_path in dirs_to_remove:
        if dir_path.exists():
            shutil.rmtree(dir_path)
            print_success(f"删除: {dir_path}")
    
    files_to_remove = [
        "run_app.py",
        "run_app.spec",
    ]
    for file in files_to_remove:
        if Path(file).exists():
            Path(file).unlink()
            print_success(f"删除: {file}")


def main():
    """主函数"""
    print_header(f"打包 {PROJECT_NAME} v{PROJECT_VERSION}")
    
    # 检查 Python 版本
    if sys.version_info < MIN_PYTHON_VERSION:
        print_error(f"Python 版本过低，需要 >= {'.'.join(map(str, MIN_PYTHON_VERSION))}")
        return
    
    # 检查 PyInstaller
    if not check_pyinstaller():
        print_info("尝试安装 PyInstaller...")
        if not install_pyinstaller():
            print_error("无法安装 PyInstaller，请手动安装: pip install pyinstaller")
            return
        
        # 重新检查
        if not check_pyinstaller():
            return
    
    # 清理旧的构建
    if DIST_DIR.exists():
        print_info("清理旧的构建...")
        shutil.rmtree(DIST_DIR)
    
    # 创建入口脚本
    create_entry_script()
    
    # 创建 hook 文件
    create_hook_file()
    
    # 构建可执行文件
    if not build_executable():
        print_error("构建失败")
        return
    
    # 创建分发包
    create_distribution_package()
    
    # 创建压缩包
    create_archive()
    
    # 可选：清理构建文件
    response = input("\n是否清理构建临时文件？(y/n): ").strip().lower()
    if response == 'y':
        clean_build()
    
    print_header("打包完成！")
    print_info(f"可执行文件位置: {DIST_DIR}/")
    print_info(f"分发包: JobHuntingAssistant-v{PROJECT_VERSION}-{platform.system().lower()}.zip")
    print()
    print_success("您可以将 .zip 文件分发给其他用户")
    print_success("用户无需安装 Python，解压后即可运行！")


if __name__ == "__main__":
    main()
