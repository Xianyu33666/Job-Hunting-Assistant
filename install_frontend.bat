@echo off
chcp 65001 >nul
echo ============================================
echo    Install Frontend Dependencies
echo ============================================
echo.

cd /d "%~dp0frontend"

echo Installing dependencies...
npm install

echo.
echo ============================================
echo    Done!
echo ============================================
echo.
echo Run: start_frontend.bat

pause
