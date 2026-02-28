@echo off
echo ============================================
echo    停止所有服务
echo ============================================
echo.

echo [1/2] 停止后端服务...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq *uvicorn*" 2>nul
if %errorlevel% == 0 (
    echo 后端已停止
) else (
    echo 后端进程未运行或已停止
)

echo.
echo [2/2] 停止前端服务...
taskkill /F /IM node.exe /FI "WINDOWTITLE eq *npm*" 2>nul
if %errorlevel% == 0 (
    echo 前端已停止
) else (
    echo 前端进程未运行或已停止
)

echo.
echo ============================================
echo    所有服务已停止
echo ============================================
echo.
pause