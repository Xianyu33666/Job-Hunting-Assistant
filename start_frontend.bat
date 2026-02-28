@echo off
echo ============================================
echo    启动前端服务 (React)
echo ============================================
echo.

cd /d "%~dp0frontend"

echo 启动中...
npm run dev

pause
