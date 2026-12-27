@echo off
chcp 65001
echo 正在初始化报销管理助手...

:: 创建项目目录结构
echo 创建目录结构...
mkdir core
mkdir ui
mkdir logs
mkdir templates
mkdir output

:: 创建 __init__.py 文件
echo 创建包初始化文件...
echo. > core\__init__.py
echo. > ui\__init__.py

:: 创建 .env 文件来设置 PYTHONPATH
echo 创建环境变量配置...
echo PYTHONPATH=%CD% > .env

:: 创建 requirements.txt
echo 创建依赖文件...
echo PyQt6>=6.4.0 > requirements.txt
echo pandas>=1.5.0 >> requirements.txt
echo opencv-python>=4.6.0 >> requirements.txt
echo pytesseract>=3.0.10 >> requirements.txt
echo pypdf>=3.0.0 >> requirements.txt
echo openpyxl>=3.0.10 >> requirements.txt
echo Pillow>=9.0.0 >> requirements.txt
echo python-dotenv >> requirements.txt

:: 检查 Python 是否安装
python --version > nul 2>&1
if errorlevel 1 (
    echo Python未安装！请先安装Python 3.8或更高版本。
    pause
    exit /b 1
)

:: 创建虚拟环境
echo 创建虚拟环境...
python -m venv venv

:: 激活虚拟环境并安装依赖
echo 安装依赖...
call venv\Scripts\activate
pip install -r requirements.txt

:: 创建启动脚本
echo 创建启动脚本...
echo @echo off > start.bat
echo call venv\Scripts\activate >> start.bat
echo set PYTHONPATH=%CD% >> start.bat
echo python main.py >> start.bat
echo pause >> start.bat

echo 初始化完成！
echo 请将程序文件放置在对应目录中：
echo - main.py         → 根目录
echo - parser.py       → core目录
echo - validator.py    → core目录
echo - exporter.py     → core目录
echo - main_window.py  → ui目录

echo.
echo 使用方法：
echo 1. 将所有Python源代码文件放置到对应目录
echo 2. 运行 start.bat 启动程序

pause 