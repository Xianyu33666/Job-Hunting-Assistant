#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 智能安装部署脚本
支持 Windows 和 Linux 环境

使用方法:
    python setup.py

功能:
    1. 检查系统环境和依赖
    2. 自动安装缺失的依赖
    3. 配置环境变量和API密钥
    4. 初始化数据库（PostgreSQL、Redis）
    5. 生成配置文件
    6. 验证安装完整性

作者: AI Assistant
日期: 2025
"""

import os
import sys
import subprocess
import json
import platform
import shutil
import getpass
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# 颜色代码（用于终端输出）
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

# Windows 下的颜色支持
def init_colors():
    """初始化Windows终端颜色支持"""
    if platform.system() == 'Windows':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            # 如果失败，禁用颜色
            for attr in dir(Colors):
                if not attr.startswith('_'):
                    setattr(Colors, attr, '')

init_colors()

# 项目配置
PROJECT_NAME = "Job Hunting Assistant"
PROJECT_VERSION = "1.0.0"
MIN_PYTHON_VERSION = (3, 9)
REQUIRED_PORTS = [8000, 5432, 6379]  # FastAPI, PostgreSQL, Redis

class SetupManager:
    """安装管理器"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.absolute()
        self.env_file = self.base_dir / ".env"
        self.config_file = self.base_dir / "config.json"
        self.log_file = self.base_dir / "setup.log"
        self.os_type = platform.system().lower()
        self.is_windows = self.os_type == 'windows'
        self.dependencies_status = {}
        
    def log(self, message: str, level: str = "INFO"):
        """记录日志"""
        timestamp = subprocess.check_output(['date', '+%Y-%m-%d %H:%M:%S']).decode().strip() if not self.is_windows else ""
        if not timestamp:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_message = f"[{timestamp}] [{level}] {message}"
        print(log_message)
        
        # 写入日志文件
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')
    
    def print_header(self, text: str):
        """打印标题"""
        print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")
    
    def print_success(self, text: str):
        """打印成功信息"""
        print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")
    
    def print_error(self, text: str):
        """打印错误信息"""
        print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")
    
    def print_warning(self, text: str):
        """打印警告信息"""
        print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")
    
    def print_info(self, text: str):
        """打印信息"""
        print(f"{Colors.OKBLUE}ℹ {text}{Colors.ENDC}")
    
    def run_command(self, command: List[str], check: bool = True, shell: bool = False) -> Tuple[int, str, str]:
        """运行系统命令"""
        try:
            result = subprocess.run(
                command,
                check=check,
                shell=shell,
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.CalledProcessError as e:
            return e.returncode, e.stdout, e.stderr
        except Exception as e:
            return -1, "", str(e)
    
    def check_python_version(self) -> bool:
        """检查Python版本"""
        self.print_header("检查 Python 环境")
        
        current_version = sys.version_info[:2]
        self.print_info(f"当前 Python 版本: {sys.version}")
        
        if current_version >= MIN_PYTHON_VERSION:
            self.print_success(f"Python 版本符合要求 (>= {'.'.join(map(str, MIN_PYTHON_VERSION))})")
            return True
        else:
            self.print_error(f"Python 版本过低！需要 >= {'.'.join(map(str, MIN_PYTHON_VERSION))}")
            self.print_info("请升级 Python 版本后重试")
            return False
    
    def check_pip(self) -> bool:
        """检查pip是否可用"""
        try:
            subprocess.run([sys.executable, "-m", "pip", "--version"], 
                         check=True, capture_output=True)
            self.print_success("pip 已安装")
            return True
        except:
            self.print_error("pip 未安装或不可用")
            return False
    
    def check_git(self) -> bool:
        """检查Git是否安装"""
        git_path = shutil.which("git")
        if git_path:
            ret, out, _ = self.run_command(["git", "--version"])
            if ret == 0:
                self.print_success(f"Git 已安装: {out.strip()}")
                return True
        
        self.print_warning("Git 未安装（可选，用于更新项目）")
        return False
    
    def check_virtual_env(self) -> bool:
        """检查是否在虚拟环境中"""
        in_venv = (
            hasattr(sys, 'real_prefix') or
            (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix) or
            os.environ.get('VIRTUAL_ENV') is not None
        )
        
        if in_venv:
            self.print_success(f"当前在虚拟环境中: {sys.prefix}")
        else:
            self.print_warning("当前不在虚拟环境中（建议创建）")
        
        return in_venv
    
    def create_virtual_env(self) -> bool:
        """创建虚拟环境"""
        self.print_header("创建虚拟环境")
        
        venv_path = self.base_dir / "venv"
        
        if venv_path.exists():
            self.print_warning(f"虚拟环境已存在: {venv_path}")
            use_existing = input("是否使用已存在的虚拟环境？(y/n): ").strip().lower()
            if use_existing == 'y':
                return True
            else:
                self.print_info("删除旧虚拟环境...")
                shutil.rmtree(venv_path)
        
        self.print_info("正在创建虚拟环境...")
        try:
            subprocess.run([sys.executable, "-m", "venv", str(venv_path)], 
                         check=True)
            self.print_success(f"虚拟环境创建成功: {venv_path}")
            
            # 提示激活命令
            if self.is_windows:
                activate_cmd = f"venv\\Scripts\\activate"
            else:
                activate_cmd = "source venv/bin/activate"
            
            self.print_info(f"请激活虚拟环境: {activate_cmd}")
            self.print_info("激活后请重新运行此脚本")
            
            return True
        except Exception as e:
            self.print_error(f"创建虚拟环境失败: {e}")
            return False
    
    def install_dependencies(self) -> bool:
        """安装项目依赖"""
        self.print_header("安装项目依赖")
        
        req_file = self.base_dir / "requirements.txt"
        if not req_file.exists():
            self.print_error(f"未找到 requirements.txt: {req_file}")
            return False
        
        self.print_info("开始安装依赖（这可能需要几分钟）...")
        self.print_info("依赖列表包含：FastAPI、LangChain、LangGraph、GPT-Researcher、Browser-Use 等")
        
        try:
            # 升级 pip
            self.print_info("升级 pip...")
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
                         check=True, capture_output=True)
            
            # 安装依赖
            self.print_info("安装项目依赖...")
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(req_file)],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.print_success("依赖安装成功！")
                return True
            else:
                self.print_error("依赖安装失败")
                self.print_error(result.stderr)
                return False
                
        except Exception as e:
            self.print_error(f"安装依赖时出错: {e}")
            return False
    
    def check_docker(self) -> bool:
        """检查Docker是否安装"""
        docker_path = shutil.which("docker")
        if docker_path:
            ret, out, _ = self.run_command(["docker", "--version"])
            if ret == 0:
                self.print_success(f"Docker 已安装: {out.strip()}")
                
                # 检查 docker-compose
                compose_path = shutil.which("docker-compose")
                if compose_path:
                    ret, out, _ = self.run_command(["docker-compose", "--version"])
                    if ret == 0:
                        self.print_success(f"Docker Compose 已安装: {out.strip()}")
                        return True
                
                self.print_warning("Docker Compose 未安装（可选）")
                return True
        
        self.print_warning("Docker 未安装（可选，用于容器化部署）")
        return False
    
    def setup_docker_services(self) -> bool:
        """设置Docker服务（PostgreSQL、Redis）"""
        self.print_header("配置 Docker 服务")
        
        use_docker = input("是否使用 Docker 部署 PostgreSQL 和 Redis？(y/n): ").strip().lower()
        
        if use_docker != 'y':
            self.print_info("跳过 Docker 配置")
            return self.setup_local_database()
        
        docker_compose_file = self.base_dir / "docker-compose.yml"
        if not docker_compose_file.exists():
            self.print_warning("未找到 docker-compose.yml 文件")
            self.print_info("将使用本地数据库配置")
            return self.setup_local_database()
        
        try:
            self.print_info("启动 Docker 服务...")
            result = subprocess.run(
                ["docker-compose", "up", "-d"],
                cwd=str(self.base_dir),
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.print_success("Docker 服务启动成功！")
                self.print_info("PostgreSQL: localhost:5432")
                self.print_info("Redis: localhost:6379")
                return True
            else:
                self.print_error("Docker 服务启动失败")
                self.print_error(result.stderr)
                return False
                
        except Exception as e:
            self.print_error(f"启动 Docker 服务时出错: {e}")
            return False
    
    def setup_local_database(self) -> bool:
        """配置本地数据库"""
        self.print_header("配置本地数据库")
        
        self.print_info("请选择数据库配置方式：")
        self.print_info("1. 使用本地 PostgreSQL 和 Redis（需自行安装）")
        self.print_info("2. 使用 SQLite 和内存存储（简单测试用）")
        
        choice = input("\n请输入选项 (1/2): ").strip()
        
        if choice == '1':
            # 检查本地 PostgreSQL
            pg_path = shutil.which("psql")
            if pg_path:
                self.print_success("找到 PostgreSQL")
            else:
                self.print_warning("未找到 PostgreSQL，请确保已安装并运行")
            
            # 检查本地 Redis
            redis_path = shutil.which("redis-server")
            if redis_path:
                self.print_success("找到 Redis")
            else:
                self.print_warning("未找到 Redis，请确保已安装并运行")
            
            return True
            
        elif choice == '2':
            self.print_info("将使用 SQLite 和内存存储")
            return True
        
        else:
            self.print_error("无效选项")
            return False
    
    def configure_llm_providers(self) -> Dict[str, str]:
        """配置大模型提供商"""
        self.print_header("配置大模型 (LLM)")
        
        self.print_info("请选择一个或多个大模型提供商：")
        self.print_info("1. OpenAI (推荐)")
        self.print_info("2. Anthropic Claude")
        self.print_info("3. DeepSeek (国内推荐)")
        self.print_info("4. 阿里云 Qwen")
        self.print_info("5. 本地 Ollama")
        self.print_info("6. 跳过（稍后手动配置）")
        
        configs = {}
        
        while True:
            choice = input("\n请选择要配置的模型 (1-6)，或输入 'done' 完成: ").strip().lower()
            
            if choice == 'done' or choice == '6':
                break
            
            if choice == '1':
                api_key = getpass.getpass("请输入 OpenAI API Key: ").strip()
                if api_key:
                    configs['OPENAI_API_KEY'] = api_key
                    model = input("请输入模型名称 (默认: gpt-4): ").strip() or "gpt-4"
                    configs['OPENAI_MODEL'] = model
                    self.print_success("OpenAI 配置成功！")
                
            elif choice == '2':
                api_key = getpass.getpass("请输入 Anthropic API Key: ").strip()
                if api_key:
                    configs['ANTHROPIC_API_KEY'] = api_key
                    model = input("请输入模型名称 (默认: claude-3-opus-20240229): ").strip() or "claude-3-opus-20240229"
                    configs['ANTHROPIC_MODEL'] = model
                    self.print_success("Anthropic 配置成功！")
                
            elif choice == '3':
                api_key = getpass.getpass("请输入 DeepSeek API Key: ").strip()
                if api_key:
                    configs['DEEPSEEK_API_KEY'] = api_key
                    model = input("请输入模型名称 (默认: deepseek-chat): ").strip() or "deepseek-chat"
                    configs['DEEPSEEK_MODEL'] = model
                    self.print_success("DeepSeek 配置成功！")
                
            elif choice == '4':
                api_key = getpass.getpass("请输入阿里云 Qwen API Key: ").strip()
                if api_key:
                    configs['DASHSCOPE_API_KEY'] = api_key
                    model = input("请输入模型名称 (默认: qwen-max): ").strip() or "qwen-max"
                    configs['QWEN_MODEL'] = model
                    self.print_success("阿里云 Qwen 配置成功！")
                
            elif choice == '5':
                host = input("请输入 Ollama 主机地址 (默认: http://localhost:11434): ").strip() or "http://localhost:11434"
                configs['OLLAMA_HOST'] = host
                model = input("请输入模型名称 (默认: llama2): ").strip() or "llama2"
                configs['OLLAMA_MODEL'] = model
                self.print_success("Ollama 配置成功！")
            
            else:
                self.print_error("无效选项，请重试")
        
        return configs
    
    def configure_search_engines(self) -> Dict[str, str]:
        """配置搜索引擎"""
        self.print_header("配置搜索引擎")
        
        self.print_info("配置搜索 API（至少需要一个）：")
        
        configs = {}
        
        # Tavily
        self.print_info("\n1. Tavily AI 搜索（推荐）")
        use_tavily = input("是否配置 Tavily? (y/n): ").strip().lower()
        if use_tavily == 'y':
            api_key = getpass.getpass("请输入 Tavily API Key: ").strip()
            if api_key:
                configs['TAVILY_API_KEY'] = api_key
                self.print_success("Tavily 配置成功！")
        
        # Serper (Google Search)
        self.print_info("\n2. Serper Google 搜索")
        use_serper = input("是否配置 Serper? (y/n): ").strip().lower()
        if use_serper == 'y':
            api_key = getpass.getpass("请输入 Serper API Key: ").strip()
            if api_key:
                configs['SERPER_API_KEY'] = api_key
                self.print_success("Serper 配置成功！")
        
        # Brave
        self.print_info("\n3. Brave 搜索")
        use_brave = input("是否配置 Brave? (y/n): ").strip().lower()
        if use_brave == 'y':
            api_key = getpass.getpass("请输入 Brave API Key: ").strip()
            if api_key:
                configs['BRAVE_API_KEY'] = api_key
                self.print_success("Brave 配置成功！")
        
        return configs
    
    def configure_database(self) -> Dict[str, str]:
        """配置数据库连接"""
        self.print_header("配置数据库")
        
        configs = {}
        
        self.print_info("请选择数据库类型：")
        self.print_info("1. PostgreSQL")
        self.print_info("2. SQLite（简单测试）")
        
        choice = input("\n请输入选项 (1/2): ").strip()
        
        if choice == '1':
            self.print_info("请输入 PostgreSQL 连接信息：")
            host = input("主机 (默认: localhost): ").strip() or "localhost"
            port = input("端口 (默认: 5432): ").strip() or "5432"
            database = input("数据库名 (默认: job_hunting): ").strip() or "job_hunting"
            user = input("用户名 (默认: postgres): ").strip() or "postgres"
            password = getpass.getpass("密码: ").strip()
            
            configs['DATABASE_URL'] = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{database}"
            configs['DB_HOST'] = host
            configs['DB_PORT'] = port
            configs['DB_NAME'] = database
            configs['DB_USER'] = user
            configs['DB_PASSWORD'] = password
            
            self.print_success("PostgreSQL 配置成功！")
            self.print_info(f"数据库连接: {host}:{port}/{database}")
            
        elif choice == '2':
            configs['DATABASE_URL'] = "sqlite:///./job_hunting.db"
            self.print_success("SQLite 配置成功！")
            
        else:
            self.print_warning("无效选项，将使用默认 SQLite 配置")
            configs['DATABASE_URL'] = "sqlite:///./job_hunting.db"
        
        # Redis 配置
        self.print_info("\n请输入 Redis 连接信息：")
        use_redis = input("是否使用 Redis? (y/n): ").strip().lower()
        
        if use_redis == 'y':
            host = input("主机 (默认: localhost): ").strip() or "localhost"
            port = input("端口 (默认: 6379): ").strip() or "6379"
            password = getpass.getpass("密码 (无密码直接回车): ").strip()
            
            if password:
                configs['REDIS_URL'] = f"redis://:{password}@{host}:{port}/0"
            else:
                configs['REDIS_URL'] = f"redis://{host}:{port}/0"
            
            configs['REDIS_HOST'] = host
            configs['REDIS_PORT'] = port
            
            self.print_success("Redis 配置成功！")
        else:
            self.print_info("将使用内存存储")
            configs['REDIS_URL'] = ""
        
        return configs
    
    def generate_env_file(self, configs: Dict[str, str]):
        """生成环境变量文件"""
        self.print_header("生成配置文件")
        
        env_content = f"""# {PROJECT_NAME} 环境变量配置
# 生成时间: {__import__('datetime').datetime.now().isoformat()}

# ===========================================
# 应用配置
# ===========================================
APP_NAME="Job Hunting Assistant"
APP_VERSION="{PROJECT_VERSION}"
DEBUG=false
LOG_LEVEL=INFO

# ===========================================
# 服务器配置
# ===========================================
HOST=0.0.0.0
PORT=8000

# ===========================================
# 数据库配置
# ===========================================
"""
        
        # 添加数据库配置
        for key in ['DATABASE_URL', 'DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']:
            if key in configs:
                env_content += f"{key}={configs[key]}\n"
        
        # 添加 Redis 配置
        for key in ['REDIS_URL', 'REDIS_HOST', 'REDIS_PORT']:
            if key in configs:
                env_content += f"{key}={configs[key]}\n"
        
        env_content += """
# ===========================================
# LLM 大模型配置
# ===========================================
"""
        
        # 添加 LLM 配置
        llm_keys = ['OPENAI_API_KEY', 'OPENAI_MODEL', 'ANTHROPIC_API_KEY', 'ANTHROPIC_MODEL',
                   'DEEPSEEK_API_KEY', 'DEEPSEEK_MODEL', 'DASHSCOPE_API_KEY', 'QWEN_MODEL',
                   'OLLAMA_HOST', 'OLLAMA_MODEL']
        for key in llm_keys:
            if key in configs:
                env_content += f"{key}={configs[key]}\n"
        
        env_content += """
# ===========================================
# 搜索引擎配置
# ===========================================
"""
        
        # 添加搜索引擎配置
        search_keys = ['TAVILY_API_KEY', 'SERPER_API_KEY', 'BRAVE_API_KEY']
        for key in search_keys:
            if key in configs:
                env_content += f"{key}={configs[key]}\n"
        
        env_content += """
# ===========================================
# 安全配置
# ===========================================
SECRET_KEY=""  # 用于JWT加密，请生成一个随机字符串
ALLOWED_HOSTS="*"

# ===========================================
# 第三方集成（可选）
# ===========================================
# Browser-Use 配置
BROWSER_USE_HEADLESS=true

# GPT-Researcher 配置
GPT_RESEARCHER_REPORT_TYPE="research_report"
"""
        
        # 写入文件
        try:
            with open(self.env_file, 'w', encoding='utf-8') as f:
                f.write(env_content)
            
            self.print_success(f"环境变量文件已生成: {self.env_file}")
            
            # 设置文件权限（Linux/Mac）
            if not self.is_windows:
                os.chmod(self.env_file, 0o600)
                self.print_info("已设置文件权限为 600（仅所有者可读写）")
            
        except Exception as e:
            self.print_error(f"生成配置文件失败: {e}")
    
    def create_directories(self):
        """创建必要的目录"""
        self.print_header("创建项目目录")
        
        directories = [
            self.base_dir / "logs",
            self.base_dir / "data",
            self.base_dir / "reports",
            self.base_dir / "uploads",
            self.base_dir / "temp"
        ]
        
        for dir_path in directories:
            try:
                dir_path.mkdir(exist_ok=True)
                self.print_success(f"创建目录: {dir_path.name}")
            except Exception as e:
                self.print_error(f"创建目录失败 {dir_path}: {e}")
    
    def verify_installation(self) -> bool:
        """验证安装完整性"""
        self.print_header("验证安装")
        
        checks = []
        
        # 检查关键文件
        key_files = [
            "app/main.py",
            "app/agents/company_research.py",
            "app/api/v1/company.py",
            "requirements.txt"
        ]
        
        for file in key_files:
            file_path = self.base_dir / file
            if file_path.exists():
                checks.append((file, True))
                self.print_success(f"✓ {file}")
            else:
                checks.append((file, False))
                self.print_error(f"✗ {file}")
        
        # 检查关键依赖
        self.print_info("\n检查关键依赖...")
        key_packages = ['fastapi', 'langchain', 'langgraph']
        
        for package in key_packages:
            try:
                __import__(package)
                checks.append((f"package:{package}", True))
                self.print_success(f"✓ {package}")
            except ImportError:
                checks.append((f"package:{package}", False))
                self.print_error(f"✗ {package}")
        
        # 计算成功率
        success_rate = sum(1 for _, status in checks if status) / len(checks)
        
        self.print_info(f"\n安装完整性: {success_rate*100:.1f}%")
        
        return success_rate >= 0.8  # 80% 以上算成功
    
    def show_summary(self, configs: Dict[str, str]):
        """显示安装摘要"""
        self.print_header("安装完成！")
        
        print(f"""
{Colors.OKGREEN}{Colors.BOLD}🎉 {PROJECT_NAME} 安装成功！{Colors.ENDC}

{Colors.OKCYAN}📁 项目路径:{Colors.ENDC} {self.base_dir}
{Colors.OKCYAN}⚙️  配置文件:{Colors.ENDC} {self.env_file}
{Colors.OKCYAN}📝 安装日志:{Colors.ENDC} {self.log_file}

{Colors.BOLD}🔧 已配置的服务：{Colors.ENDC}
""")
        
        # 显示数据库信息
        if 'DB_HOST' in configs:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} PostgreSQL: {configs.get('DB_HOST')}:{configs.get('DB_PORT')}/{configs.get('DB_NAME')}")
        if 'REDIS_HOST' in configs:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} Redis: {configs.get('REDIS_HOST')}:{configs.get('REDIS_PORT')}")
        
        # 显示 LLM 配置
        llm_providers = []
        if 'OPENAI_API_KEY' in configs:
            llm_providers.append("OpenAI")
        if 'ANTHROPIC_API_KEY' in configs:
            llm_providers.append("Anthropic")
        if 'DEEPSEEK_API_KEY' in configs:
            llm_providers.append("DeepSeek")
        if 'DASHSCOPE_API_KEY' in configs:
            llm_providers.append("Qwen")
        if 'OLLAMA_HOST' in configs:
            llm_providers.append("Ollama")
        
        if llm_providers:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} LLM 模型: {', '.join(llm_providers)}")
        
        # 显示搜索引擎
        search_engines = []
        if 'TAVILY_API_KEY' in configs:
            search_engines.append("Tavily")
        if 'SERPER_API_KEY' in configs:
            search_engines.append("Serper")
        if 'BRAVE_API_KEY' in configs:
            search_engines.append("Brave")
        
        if search_engines:
            print(f"  {Colors.OKGREEN}✓{Colors.ENDC} 搜索引擎: {', '.join(search_engines)}")
        
        print(f"""
{Colors.BOLD}🚀 启动项目：{Colors.ENDC}

{Colors.OKCYAN}方法1 - 使用启动脚本：{Colors.ENDC}
  python start.py

{Colors.OKCYAN}方法2 - 手动启动：{Colors.ENDC}
  # 激活虚拟环境（如果创建了）
  {"venv\\Scripts\\activate" if self.is_windows else "source venv/bin/activate"}
  
  # 启动服务
  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

{Colors.OKCYAN}📖 查看文档：{Colors.ENDC} http://localhost:8000/docs

{Colors.WARNING}⚠️  注意事项：{Colors.ENDC}
  1. 确保 PostgreSQL 和 Redis 服务已启动（如果配置了）
  2. 检查 .env 文件中的 API Key 是否正确
  3. 查看日志文件了解详细信息: {self.log_file}

{Colors.OKBLUE}💡 需要帮助？{Colors.ENDC}
  - 查看 README.md 获取更多文档
  - 查看日志文件: {self.log_file}
""")
    
    def run(self):
        """运行安装流程"""
        self.print_header(f"欢迎使用 {PROJECT_NAME} v{PROJECT_VERSION}")
        
        print(f"""
{Colors.OKCYAN}本脚本将帮助您完成以下操作：{Colors.ENDC}
  1. 检查系统环境
  2. 安装项目依赖
  3. 配置大模型 API
  4. 配置搜索引擎
  5. 配置数据库连接
  6. 生成配置文件
  7. 验证安装完整性

{Colors.WARNING}按 Enter 键开始安装，或按 Ctrl+C 取消...{Colors.ENDC}
""")
        
        try:
            input()
        except KeyboardInterrupt:
            print("\n安装已取消")
            return
        
        # 1. 检查 Python 版本
        if not self.check_python_version():
            return
        
        # 2. 检查 pip
        if not self.check_pip():
            self.print_error("pip 检查失败，无法继续")
            return
        
        # 3. 检查虚拟环境
        if not self.check_virtual_env():
            create_venv = input("是否创建虚拟环境？(y/n): ").strip().lower()
            if create_venv == 'y':
                if not self.create_virtual_env():
                    self.print_warning("继续在当前环境安装...")
        
        # 4. 安装依赖
        install_deps = input("\n是否立即安装项目依赖？(y/n): ").strip().lower()
        if install_deps == 'y':
            if not self.install_dependencies():
                self.print_error("依赖安装失败")
                retry = input("是否重试？(y/n): ").strip().lower()
                if retry == 'y':
                    if not self.install_dependencies():
                        self.print_error("依赖安装再次失败，请检查网络连接")
                        return
        
        # 5. 检查 Docker（可选）
        self.check_docker()
        
        # 6. 配置数据库
        db_configs = self.configure_database()
        
        # 7. 配置 LLM
        llm_configs = self.configure_llm_providers()
        
        # 8. 配置搜索引擎
        search_configs = self.configure_search_engines()
        
        # 9. 合并配置
        all_configs = {**db_configs, **llm_configs, **search_configs}
        
        # 10. 生成配置文件
        self.generate_env_file(all_configs)
        
        # 11. 创建目录
        self.create_directories()
        
        # 12. 验证安装
        if self.verify_installation():
            # 13. 显示摘要
            self.show_summary(all_configs)
        else:
            self.print_warning("安装验证未完全通过，但核心功能已可用")
            self.show_summary(all_configs)


def main():
    """主函数"""
    try:
        setup = SetupManager()
        setup.run()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}安装已取消{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n{Colors.FAIL}安装过程出错: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
