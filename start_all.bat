@echo off
echo ========================================
echo  文档智能处理系统 - 全栈启动
echo ========================================
echo.

echo [INFO] 启动后端服务...
start "后端服务" cmd /k call "%~dp0start_backend.bat"

timeout /t 5 /nobreak >nul

echo [INFO] 启动前端服务...
start "前端服务" cmd /k call "%~dp0start_frontend.bat"

echo.
echo [INFO] 服务启动完成！
echo [INFO] 前端访问: http://localhost:3000
echo [INFO] 后端API:  http://localhost:8000
echo [INFO] API文档:  http://localhost:8000/docs
echo.
pause
