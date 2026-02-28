#!/usr/bin/env python3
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
        print("
启动服务...")
        print("访问地址: http://localhost:8000")
        print("API 文档: http://localhost:8000/docs")
        print("
按 Ctrl+C 停止服务
")
        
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
