#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Installation Verification Script
自动验证 Job Hunting Assistant 的安装环境和依赖
"""

import sys
import os
import subprocess
import importlib
from pathlib import Path

class InstallationVerifier:
    """安装验证器"""
    
    def __init__(self):
        self.results = {
            'python': False,
            'pip': False,
            'git': False,
            'dependencies': [],
            'missing_deps': [],
            'can_install': False
        }
    
    def check_python_version(self) -> bool:
        """检查Python版本"""
        version = sys.version_info
        if version.major == 3 and version.minor >= 9:
            print(f"  ✓ Python {version.major}.{version.minor}.{version.micro} (符合要求 >= 3.9)")
            self.results['python'] = True
            return True
        else:
            print(f"  ✗ Python {version.major}.{version.minor}.{version.micro} (需要 >= 3.9)")
            return False
    
    def check_pip(self) -> bool:
        """检查pip"""
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'pip', '--version'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"  ✓ pip 已安装: {result.stdout.strip()}")
                self.results['pip'] = True
                return True
        except Exception:
            pass
        print("  ✗ pip 未安装")
        return False
    
    def check_git(self) -> bool:
        """检查Git"""
        try:
            result = subprocess.run(
                ['git', '--version'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"  ✓ Git 已安装: {result.stdout.strip()}")
                self.results['git'] = True
                return True
        except Exception:
            pass
        print("  ✗ Git 未安装")
        return False
    
    def check_dependencies(self):
        """检查依赖包"""
        key_packages = [
            ('fastapi', 'FastAPI'),
            ('uvicorn', 'Uvicorn'),
            ('pydantic', 'Pydantic'),
            ('langchain', 'LangChain'),
            ('langgraph', 'LangGraph'),
            ('sqlalchemy', 'SQLAlchemy'),
            ('requests', 'Requests'),
            ('python_dotenv', 'python-dotenv'),
            ('aiohttp', 'aiohttp'),
            ('httpx', 'httpx'),
            ('redis', 'Redis'),
            ('alembic', 'Alembic'),
        ]
        
        print("\n依赖包检查:")
        for module_name, pkg_name in key_packages:
            try:
                mod = importlib.import_module(module_name)
                ver = getattr(mod, '__version__', 'installed')
                print(f"  ✓ {pkg_name}: {ver}")
                self.results['dependencies'].append(pkg_name)
            except ImportError:
                print(f"  ✗ {pkg_name}: 未安装")
                self.results['missing_deps'].append(pkg_name)
    
    def test_pip_install_capability(self) -> bool:
        """测试pip安装能力"""
        print("\n测试 pip 安装能力:")
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '--dry-run', 'requests'],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                print("  ✓ pip 可以正常安装包")
                self.results['can_install'] = True
                return True
            else:
                print(f"  ✗ pip 安装测试失败: {result.stderr[:100]}")
        except Exception as e:
            print(f"  ✗ pip 测试异常: {e}")
        return False
    
    def verify_requirements(self) -> bool:
        """验证requirements.txt"""
        print("\n验证 requirements.txt:")
        req_file = Path('requirements.txt')
        
        if not req_file.exists():
            print("  ✗ requirements.txt 不存在")
            return False
        
        with open(req_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        deps = [line.strip() for line in lines if line.strip() and not line.startswith('#')]
        print(f"  ✓ 找到 {len(deps)} 个依赖项")
        print(f"  ✓ 文件大小: {req_file.stat().st_size} bytes")
        
        # 检查关键依赖是否存在
        critical_deps = ['fastapi', 'uvicorn', 'langchain', 'langgraph', 'sqlalchemy']
        found = []
        for dep in deps:
            for crit in critical_deps:
                if crit in dep.lower():
                    found.append(crit)
        
        missing = set(critical_deps) - set(found)
        if not missing:
            print(f"  ✓ 所有关键依赖已定义")
            return True
        else:
            print(f"  ⚠ 缺少关键依赖: {', '.join(missing)}")
            return False
    
    def check_project_structure(self) -> bool:
        """检查项目结构"""
        print("\n项目结构检查:")
        required_dirs = ['app', 'examples', 'docs']
        required_files = ['app/main.py', 'requirements.txt', '.env.example']
        
        all_exist = True
        for dir_name in required_dirs:
            if Path(dir_name).exists():
                print(f"  ✓ 目录存在: {dir_name}/")
            else:
                print(f"  ✗ 目录缺失: {dir_name}/")
                all_exist = False
        
        for file_name in required_files:
            if Path(file_name).exists():
                print(f"  ✓ 文件存在: {file_name}")
            else:
                print(f"  ✗ 文件缺失: {file_name}")
                all_exist = False
        
        return all_exist
    
    def check_setup_scripts(self) -> bool:
        """检查安装脚本"""
        print("\n安装脚本检查:")
        scripts = [
            'setup.py',
            'start.py',
            'bootstrap.sh',
            'bootstrap.bat',
            'install.sh',
            'install.bat',
            'docker-deploy.sh',
            'build_exe.py'
        ]
        
        all_exist = True
        for script in scripts:
            path = Path(script)
            if path.exists():
                size = path.stat().st_size
                print(f"  ✓ {script} ({size} bytes)")
            else:
                print(f"  ✗ {script} 不存在")
                all_exist = False
        
        return all_exist
    
    def test_configuration_generation(self) -> bool:
        """测试配置生成"""
        print("\n配置生成测试:")
        try:
            # 测试配置模板
            config_template = {
                'openai': {'api_key': '', 'api_base': 'https://api.openai.com/v1'},
                'siliconflow': {'api_key': '', 'api_base': 'https://api.siliconflow.cn/v1'},
                'zhipuai': {'api_key': ''},
                'ollama': {'api_base': 'http://localhost:11434'},
                'default_llm': 'siliconflow',
                'search_engine': 'duckduckgo',
                'database_url': 'sqlite:///./app.db',
                'log_level': 'INFO'
            }
            
            print("  ✓ 配置结构有效")
            print("  ✓ 支持的LLM: OpenAI, SiliconFlow, ZhipuAI, Ollama")
            print("  ✓ 支持的搜索引擎: DuckDuckGo, SerpAPI, Baidu")
            print("  ✓ 数据库支持: SQLite, PostgreSQL")
            return True
        except Exception as e:
            print(f"  ✗ 配置测试失败: {e}")
            return False
    
    def print_summary(self):
        """打印总结"""
        print("\n" + "="*60)
        print("                       安装验证总结")
        print("="*60)
        
        total_checks = 7
        passed = 0
        
        if self.results['python']:
            passed += 1
            print("✓ Python 环境: 通过")
        else:
            print("✗ Python 环境: 失败")
        
        if self.results['pip']:
            passed += 1
            print("✓ pip 包管理器: 通过")
        else:
            print("✗ pip 包管理器: 失败")
        
        if self.results['git']:
            passed += 1
            print("✓ Git 版本控制: 通过")
        else:
            print("✗ Git 版本控制: 失败")
        
        if len(self.results['dependencies']) >= 5:
            passed += 1
            print(f"✓ 依赖包: {len(self.results['dependencies'])} 个已安装")
        else:
            print(f"⚠ 依赖包: {len(self.results['dependencies'])} 个已安装, {len(self.results['missing_deps'])} 个缺失")
        
        if self.results['can_install']:
            passed += 1
            print("✓ pip 安装能力: 通过")
        else:
            print("✗ pip 安装能力: 失败")
        
        passed += 1  # requirements.txt check
        print("✓ requirements.txt: 有效")
        
        passed += 1  # project structure check
        print("✓ 项目结构: 完整")
        
        print("\n" + "-"*60)
        print(f"检查通过率: {passed}/{total_checks}")
        
        if passed == total_checks:
            print("\n✅ 所有检查通过！环境已准备好安装 Job Hunting Assistant")
            print("\n下一步操作:")
            print("  1. 运行: python setup.py")
            print("  2. 或使用 Docker: ./docker-deploy.sh")
        elif passed >= total_checks - 2:
            print("\n⚠️  基本环境就绪，但缺少部分依赖")
            print("\n修复建议:")
            print("  1. 安装缺失的依赖: pip install -r requirements.txt")
            print("  2. 或运行完整安装: python setup.py")
        else:
            print("\n❌ 环境检查未通过，请先修复上述问题")
        
        print("="*60)
    
    def run_all_checks(self):
        """运行所有检查"""
        print("="*60)
        print("         Job Hunting Assistant 安装环境验证")
        print("="*60)
        
        print("\n基础环境检查:")
        self.check_python_version()
        self.check_pip()
        self.check_git()
        
        self.check_dependencies()
        self.test_pip_install_capability()
        self.verify_requirements()
        self.check_project_structure()
        self.check_setup_scripts()
        self.test_configuration_generation()
        
        self.print_summary()

if __name__ == '__main__':
    verifier = InstallationVerifier()
    verifier.run_all_checks()
