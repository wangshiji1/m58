@echo off
echo ========================================
echo  文档智能处理系统 - 后端服务启动
echo ========================================
echo.

cd /d "%~dp0backend"

if not exist "venv" (
    echo [INFO] 创建Python虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo [INFO] 安装依赖包...
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
) else (
    call venv\Scripts\activate.bat
)

echo.
echo [INFO] 启动后端服务 (http://localhost:8000)
echo [INFO] API文档: http://localhost:8000/docs
echo.
python main.py

pause
