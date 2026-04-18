@echo off
REM Discord Bot 快速启动脚本 (Windows)

echo ========================================
echo   Discord Bot 启动脚本
echo ========================================
echo.

REM 检查 .env 文件是否存在
if not exist .env (
    echo [警告] .env 文件不存在！
    echo.
    echo 请先复制 .env.example 为 .env 并填写配置：
    echo   copy .env.example .env
    echo.
    pause
    exit /b 1
)

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python！请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 检查依赖...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [错误] 依赖安装失败！
    pause
    exit /b 1
)
echo [完成] 依赖检查通过
echo.

echo [2/3] 检查数据库连接...
echo 请确保 PostgreSQL 正在运行并且配置正确
echo.

echo [3/3] 启动 Bot...
echo ========================================
echo.

python main.py

echo.
echo ========================================
echo Bot 已停止
pause
