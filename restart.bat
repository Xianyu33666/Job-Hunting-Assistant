@echo off
chcp 65001 >nul
echo ============================================
echo    Job Hunting Assistant - 一键启动
echo ============================================
echo.
echo 注意：使用端口8001（8000被系统占用）
echo.

cd /d "%~dp0"

echo [1/4] 停止旧服务...
taskkill /F /IM python.exe 2>nul
taskkill /F /IM node.exe 2>nul
ping -n 2 127.0.0.1 >nul
echo    完成
echo.

echo [2/4] 初始化数据库...
cd backend
python -c "from app.models.base import init_db; init_db(); print('数据库就绪')" 2>nul
cd ..
echo.

echo [3/4] 启动后端服务 (端口8001)...
start "后端API - http://localhost:8001" cmd /k "cd /d %~dp0backend && color 0A && echo ======================================== && echo    后端服务启动中... && echo    地址: http://localhost:8001 && echo ======================================== && echo. && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload"
echo    等待3秒...
ping -n 4 127.0.0.1 >nul
echo.

echo [4/4] 启动前端服务 (端口3000)...
start "前端页面 - http://localhost:3000" cmd /k "cd /d %~dp0frontend && color 0B && echo ======================================== && echo    前端服务启动中... && echo    地址: http://localhost:3000 && echo ======================================== && echo. && npm run dev"
echo    等待3秒...
ping -n 4 127.0.0.1 >nul
echo.

echo ============================================
echo    所有服务已启动！
echo ============================================
echo.
echo 访问地址：
echo   🌐 前端页面: http://localhost:3000
echo   🔌 后端API: http://localhost:8001
echo   📚 API文档: http://localhost:8001/docs
echo.
echo 测试链接：
echo   http://localhost:8001/api/companies/search?q=字节跳动
echo.
echo 注意：如果8001也被占用，请修改 restart_port_8002.bat
echo.
pause