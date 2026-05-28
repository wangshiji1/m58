@echo off
echo ========================================
echo  文档智能处理系统 - 前端服务启动
echo ========================================
echo.

cd /d "%~dp0frontend"

if not exist "node_modules" (
    echo [INFO] 安装前端依赖...
    npm install
)

echo.
echo [INFO] 启动前端服务 (http://localhost:3000)
echo.
npm run dev

pause
