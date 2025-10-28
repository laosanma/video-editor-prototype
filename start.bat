@echo off
echo ========================================
echo 视频编辑原型机启动脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 检查Python依赖...
cd backend
pip install -r requirements.txt >nul 2>&1

echo [2/3] 检查配置文件...
cd ..
if not exist config.json (
    echo [警告] config.json不存在，正在从config.json.example创建...
    copy config.json.example config.json
    echo [提示] 请编辑config.json文件，填入你的API密钥
    echo.
    pause
)

echo [3/3] 启动服务器...
echo.
echo ========================================
echo 服务器即将启动...
echo 前端页面: http://localhost:5000
echo API接口: http://localhost:5000/api
echo ========================================
echo.
echo 按Ctrl+C停止服务器
echo.

cd backend
python app.py

pause
