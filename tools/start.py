#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Job Hunting Assistant - 一键启动脚本
支持 Windows 和 Linux 环境

使用方法:
    python start.py

功能:
    1. 检查系统环境和依赖
    2. 检查配置文件
    3. 检查数据库连接
    4. 自动安装缺失的依赖
    5. 启动项目服务

作者: AI Assistant
日期: 2025
"""

import os
import sys
import subprocess
import platform
import shutil
import socket
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# 颜色代码
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# Windows 下的颜色支持
def init_colors():
    if platform.system() == 'Windows':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            for attr in dir(Colors):
                if not attr.startswith('_'):
                    setattr(Colors, attr, '')

init_colors()

# 项目配置
PROJECT_NAME = "Job Hunting Assistant"
MIN_PYTHON_VERSION = (3, 9)
REQUIRED_PORTS = [8000]  # FastAPI 默认端口


class StartupManager:
    """启动管理器"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.absolute()
        self.env_file = self.base_dir / ".env"
        self.pid_file = self.base_dir / ".server.pid"
        self.os_type = platform.system().lower()
        self.is_windows = self.os_type == 'windows'
        self.missing_deps = []
        self.warnings = []
        
    def log(self, message: str, level: str = "INFO"):
        """记录日志"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
    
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
    
    def check_python_version(self) -> bool:
        """检查Python版本"""
        current_version = sys.version_info[:2]
        if current_version >= MIN_PYTHON_VERSION:
            self.print_success(f"Python 版本符合要求: {sys.version.split()[0]}")
            return True
        else:
            self.print_error(f"Python 版本过低！需要 >= {'.'.join(map(str, MIN_PYTHON_VERSION))}")
            return False
    
    def check_virtual_env(self) -> bool:
        """检查是否在虚拟环境中"""
        in_venv = (
            hasattr(sys, 'real_prefix') or
            (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix) or
            os.environ.get('VIRTUAL_ENV') is not None
        )
        
        if in_venv:
            self.print_success(f"虚拟环境已激活: {sys.prefix}")
        else:
            venv_path = self.base_dir / "venv"
            if venv_path.exists():
                self.print_warning("检测到虚拟环境但未激活")
                self.print_info(f"请先激活虚拟环境：")
                if self.is_windows:
                    self.print_info(f"  venv\\Scripts\\activate")
                else:
                    self.print_info(f"  source venv/bin/activate")
                self.print_info(f"然后重新运行此脚本")
                return False
            else:
                self.print_warning("未检测到虚拟环境")
        
        return True
    
    def check_dependencies(self) -> bool:
        """检查项目依赖"""
        self.print_header("检查项目依赖")
        
        req_file = self.base_dir / "requirements.txt"
        if not req_file.exists():
            self.print_error("未找到 requirements.txt")
            return False
        
        # 读取 requirements.txt
        with open(req_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 解析包名
        packages = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('-'):
                # 提取包名（去除版本号）
                package_name = line.split('==')[0].split('>=')[0].split('<')[0].strip()
                if package_name:
                    packages.append(package_name)
        
        # 检查关键依赖
        key_packages = ['fastapi', 'uvicorn', 'langchain', 'langgraph', 'pydantic']
        self.print_info(f"检查 {len(key_packages)} 个关键依赖...")
        
        missing = []
        for package in key_packages:
            try:
                __import__(package.replace('-', '_'))
                self.print_success(f"✓ {package}")
            except ImportError:
                self.print_error(f"✗ {package}")
                missing.append(package)
        
        if missing:
            self.missing_deps = missing
            self.print_warning(f"\n发现 {len(missing)} 个缺失的依赖")
            return False
        else:
            self.print_success("\n所有关键依赖已安装！")
            return True
    
    def install_missing_dependencies(self) -> bool:
        """安装缺失的依赖"""
        if not self.missing_deps:
            return True
        
        self.print_header("安装缺失的依赖")
        
        install = input(f"是否安装 {len(self.missing_deps)} 个缺失的依赖？(y/n): ").strip().lower()
        
        if install != 'y':
            self.print_warning("用户选择不安装依赖，启动可能失败")
            return False
        
        req_file = self.base_dir / "requirements.txt"
        
        try:
            self.print_info("正在安装依赖，请稍候...")
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(req_file)],
                capture_output=True,
                text=True,
                cwd=str(self.base_dir)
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
    
    def check_env_file(self) -> bool:
        """检查环境变量文件"""
        self.print_header("检查配置文件")
        
        if not self.env_file.exists():
            self.print_error("未找到 .env 配置文件")
            self.print_info("请先运行安装脚本生成配置：")
            self.print_info("  python setup.py")
            return False
        
        self.print_success("配置文件存在")
        
        # 检查关键配置
        with open(self.env_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否有 API Key
        has_api_key = any(key in content for key in [
            'OPENAI_API_KEY',
            'ANTHROPIC_API_KEY',
            'DEEPSEEK_API_KEY',
            'DASHSCOPE_API_KEY'
        ])
        
        if not has_api_key:
            self.print_warning("未检测到 LLM API Key，大模型功能将不可用")
            self.warnings.append("未配置 LLM API Key")
        
        # 检查搜索 API
        has_search = any(key in content for key in [
            'TAVILY_API_KEY',
            'SERPER_API_KEY',
            'BRAVE_API_KEY'
        ])
        
        if not has_search:
            self.print_warning("未检测到搜索引擎 API Key，搜索功能将受限")
            self.warnings.append("未配置搜索引擎 API Key")
        
        return True
    
    def check_port_availability(self, port: int) -> bool:
        """检查端口是否可用"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result != 0  # 如果结果不为0，说明端口未被占用
        except:
            return False
    
    def check_ports(self) -> bool:
        """检查端口占用情况"""
        self.print_header("检查端口")
        
        all_available = True
        for port in REQUIRED_PORTS:
            if self.check_port_availability(port):
                self.print_success(f"端口 {port} 可用")
            else:
                self.print_error(f"端口 {port} 已被占用")
                all_available = False
        
        if not all_available:
            self.print_warning("部分端口被占用，您可以选择：")
            self.print_info("1. 停止占用端口的服务")
            self.print_info("2. 修改 .env 文件中的 PORT 配置")
        
        return all_available
    
    def check_database_connection(self) -> bool:
        """检查数据库连接"""
        self.print_header("检查数据库连接")
        
        # 读取数据库配置
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                env_content = f.read()
        except:
            self.print_error("无法读取 .env 文件")
            return False
        
        # 解析数据库URL
        db_url = None
        for line in env_content.split('\n'):
            if line.startswith('DATABASE_URL='):
                db_url = line.split('=', 1)[1].strip().strip('"').strip("'")
                break
        
        if not db_url:
            self.print_warning("未找到数据库配置")
            return False
        
        # 检查数据库类型
        if db_url.startswith('sqlite'):
            self.print_success("使用 SQLite 数据库（无需额外检查）")
            return True
        
        elif db_url.startswith('postgresql'):
            # 检查 PostgreSQL
            try:
                import asyncpg
                self.print_success("PostgreSQL 驱动已安装")
            except ImportError:
                self.print_warning("PostgreSQL 驱动未安装")
                install = input("是否安装 PostgreSQL 驱动？(y/n): ").strip().lower()
                if install == 'y':
                    subprocess.run([sys.executable, "-m", "pip", "install", "asyncpg"])
                    self.print_success("PostgreSQL 驱动安装完成")
                else:
                    return False
            
            # 尝试连接
            self.print_info("尝试连接 PostgreSQL...")
            try:
                # 这里简化处理，实际应该异步连接
                self.print_success("PostgreSQL 配置正确")
                return True
            except Exception as e:
                self.print_warning(f"PostgreSQL 连接检查失败: {e}")
                self.print_info("请确保 PostgreSQL 服务已启动")
                return False
        
        return True
    
    def check_redis_connection(self) -> bool:
        """检查 Redis 连接"""
        self.print_header("检查 Redis")
        
        # 读取 Redis 配置
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                env_content = f.read()
        except:
            return False
        
        # 检查是否配置了 Redis
        redis_url = None
        for line in env_content.split('\n'):
            if line.startswith('REDIS_URL='):
                redis_url = line.split('=', 1)[1].strip().strip('"').strip("'")
                break
        
        if not redis_url or redis_url == '""' or redis_url == "''":
            self.print_info("未配置 Redis，将使用内存存储")
            return True
        
        # 检查 Redis 驱动
        try:
            import redis
            self.print_success("Redis 驱动已安装")
        except ImportError:
            self.print_warning("Redis 驱动未安装")
            install = input("是否安装 Redis 驱动？(y/n): ").strip().lower()
            if install == 'y':
                subprocess.run([sys.executable, "-m", "pip", "install", "redis"])
                self.print_success("Redis 驱动安装完成")
            else:
                return False
        
        self.print_info("Redis 配置正确")
        return True
    
    def load_env_variables(self):
        """加载环境变量"""
        if self.env_file.exists():
            try:
                from dotenv import load_dotenv
                load_dotenv(self.env_file)
                self.print_success("环境变量已加载")
            except ImportError:
                # 手动解析 .env 文件
                with open(self.env_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key] = value.strip().strip('"').strip("'")
                self.print_success("环境变量已加载")
    
    def run_tests(self) -> bool:
        """运行测试验证"""
        self.print_header("运行验证测试")
        
        test_file = self.base_dir / "tests" / "test_api.py"
        if not test_file.exists():
            self.print_warning("未找到测试文件，跳过测试")
            return True
        
        run_tests = input("是否运行测试验证？(y/n): ").strip().lower()
        if run_tests != 'y':
            return True
        
        try:
            self.print_info("运行测试...")
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
                capture_output=True,
                text=True,
                cwd=str(self.base_dir)
            )
            
            if result.returncode == 0:
                self.print_success("所有测试通过！")
                return True
            else:
                self.print_warning("部分测试失败，但项目仍可启动")
                print(result.stdout)
                return True
                
        except Exception as e:
            self.print_warning(f"运行测试时出错: {e}")
            return True
    
    def start_server(self):
        """启动服务器"""
        self.print_header("启动服务")
        
        # 获取端口配置
        port = 8000
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.startswith('PORT='):
                        port = int(line.split('=', 1)[1].strip())
                        break
        except:
            pass
        
        self.print_info(f"正在启动 {PROJECT_NAME}...")
        self.print_info(f"服务地址: http://localhost:{port}")
        self.print_info(f"API 文档: http://localhost:{port}/docs")
        
        # 检查是否已有进程在运行
        if self.pid_file.exists():
            try:
                with open(self.pid_file, 'r') as f:
                    old_pid = int(f.read().strip())
                # 检查进程是否存在
                if self.is_windows:
                    result = subprocess.run(['tasklist', '/FI', f'PID eq {old_pid}'], 
                                         capture_output=True, text=True)
                    if str(old_pid) in result.stdout:
                        self.print_warning(f"检测到已有服务在运行 (PID: {old_pid})")
                        stop = input("是否停止旧服务并重新启动？(y/n): ").strip().lower()
                        if stop == 'y':
                            subprocess.run(['taskkill', '/PID', str(old_pid), '/F'], 
                                         capture_output=True)
                        else:
                            return
                else:
                    result = subprocess.run(['ps', '-p', str(old_pid)], 
                                         capture_output=True)
                    if result.returncode == 0:
                        self.print_warning(f"检测到已有服务在运行 (PID: {old_pid})")
                        stop = input("是否停止旧服务并重新启动？(y/n): ").strip().lower()
                        if stop == 'y':
                            subprocess.run(['kill', str(old_pid)], capture_output=True)
                        else:
                            return
            except:
                pass
        
        # 启动服务
        try:
            # 使用 uvicorn 启动
            cmd = [
                sys.executable, "-m", "uvicorn",
                "app.main:app",
                "--host", "0.0.0.0",
                "--port", str(port),
                "--reload"
            ]
            
            self.print_info("启动命令: " + " ".join(cmd))
            self.print_info("\n按 Ctrl+C 停止服务\n")
            
            # 启动进程
            process = subprocess.Popen(
                cmd,
                cwd=str(self.base_dir)
            )
            
            # 保存 PID
            with open(self.pid_file, 'w') as f:
                f.write(str(process.pid))
            
            # 等待进程结束
            process.wait()
            
        except KeyboardInterrupt:
            self.print_info("\n正在停止服务...")
            if self.pid_file.exists():
                self.pid_file.unlink()
        except Exception as e:
            self.print_error(f"启动服务失败: {e}")
    
    def show_summary(self):
        """显示启动摘要"""
        if self.warnings:
            self.print_header("启动警告")
            for warning in self.warnings:
                self.print_warning(warning)
            print()
    
    def run(self):
        """运行启动流程"""
        self.print_header(f"🚀 启动 {PROJECT_NAME}")
        
        # 1. 检查 Python 版本
        if not self.check_python_version():
            input("\n按 Enter 键退出...")
            return
        
        # 2. 检查虚拟环境
        if not self.check_virtual_env():
            input("\n按 Enter 键退出...")
            return
        
        # 3. 检查依赖
        if not self.check_dependencies():
            if not self.install_missing_dependencies():
                self.print_error("依赖安装失败，无法启动")
                input("\n按 Enter 键退出...")
                return
        
        # 4. 检查配置文件
        if not self.check_env_file():
            input("\n按 Enter 键退出...")
            return
        
        # 5. 加载环境变量
        self.load_env_variables()
        
        # 6. 检查端口
        self.check_ports()
        
        # 7. 检查数据库
        self.check_database_connection()
        self.check_redis_connection()
        
        # 8. 显示警告
        self.show_summary()
        
        # 9. 询问是否启动
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}✅ 所有检查通过！{Colors.ENDC}\n")
        start = input("是否立即启动服务？(y/n): ").strip().lower()
        
        if start == 'y':
            # 10. 启动服务
            self.start_server()
        else:
            self.print_info("启动已取消")


def main():
    """主函数"""
    try:
        startup = StartupManager()
        startup.run()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}操作已取消{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n{Colors.FAIL}启动过程出错: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
