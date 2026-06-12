@echo off
REM Windows批处理脚本 - 快速启动网页到Word转换工具

chcp 65001 > nul
setlocal enabledelayedexpansion

echo.
echo ════════════════════════════════════════════════════════════════════════════
echo.
echo   【网页→Word 课程生成工具】
echo.
echo ════════════════════════════════════════════════════════════════════════════
echo.

REM 检查Python
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo ✗ 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 检查依赖
python -c "import openai" > nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  检测到缺少依赖库...
    echo.
    echo 正在安装依赖...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo ✗ 依赖安装失败
        pause
        exit /b 1
    )
    echo ✓ 依赖安装完成
    echo.
)

REM 检查API密钥
if "%OPENAI_API_KEY%"=="" (
    echo ⚠️  未检测到 OPENAI_API_KEY 环境变量
    echo.
    echo 请选择：
    echo [1] 现在设置API密钥（临时，仅本次会话有效）
    echo [2] 继续使用（稍后通过参数提供密钥）
    echo [3] 退出
    echo.
    set /p choice="请选择 [1-3]: "
    
    if "!choice!"=="1" (
        echo.
        set /p api_key="请输入你的OpenAI API密钥 (sk-...): "
        if "!api_key!"=="" (
            echo ✗ 密钥不能为空
            pause
            exit /b 1
        )
        set "OPENAI_API_KEY=!api_key!"
        echo ✓ 密钥已设置
        echo.
    ) else if "!choice!"=="3" (
        exit /b 0
    )
)

REM 显示菜单
echo.
echo 请选择操作：
echo [1] 交互式 - 一步步输入信息
echo [2] 命令行 - 提供URL和课程名
echo [3] 安装依赖
echo [4] 查看使用指南
echo [5] 退出
echo.
set /p choice="请选择 [1-5]: "

if "!choice!"=="1" (
    REM 交互式模式
    python webpage_to_word.py
) else if "!choice!"=="2" (
    REM 命令行模式
    echo.
    set /p url="请输入网页URL或文件路径: "
    if "!url!"=="" (
        echo ✗ URL不能为空
        pause
        exit /b 1
    )
    set /p name="请输入课程名称: "
    if "!name!"=="" (
        echo ✗ 课程名不能为空
        pause
        exit /b 1
    )
    
    set /p is_html="是否为HTML文件? (y/n): "
    set "html_flag="
    if /i "!is_html!"=="y" set "html_flag=--html"
    
    python webpage_to_word.py --url "!url!" --name "!name!" !html_flag!
) else if "!choice!"=="3" (
    REM 安装依赖
    echo 正在安装依赖...
    pip install -r requirements.txt
    if %errorlevel% equ 0 (
        echo ✓ 依赖安装完成
    ) else (
        echo ✗ 安装失败
    )
    pause
) else if "!choice!"=="4" (
    REM 查看使用指南
    if exist "AI_USAGE_GUIDE.md" (
        start notepad AI_USAGE_GUIDE.md
    ) else (
        echo ✗ 找不到使用指南文件
    )
    pause
) else if "!choice!"=="5" (
    exit /b 0
)

echo.
pause
