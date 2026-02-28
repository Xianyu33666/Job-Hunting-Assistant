@echo off
REM start_backend.bat - 启动 Job Hunting Assistant 后端

echo ============================================
echo   启动 Job Hunting Assistant 后端服务
echo ============================================
echo.

REM 检查 Python 是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请确保已安装 Python
    pause
    exit /b 1
)

echo [1/3] 检查环境配置...
REM 检查 .env 文件是否存在
if not exist ".env" (
    echo [警告] .env 文件不存在，使用默认配置
)

echo [2/3] 安装依赖...
pip install -q -r requirements.txt

echo [3/3] 启动 FastAPI 服务器...
echo.
echo 服务将在 http://localhost:8000 启动
echo 访问 http://localhost:8000/docs 查看 API 文档
echo.
echo 按 Ctrl+C 停止服务
echo.

REM 启动服务器
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
