@echo off
REM 打包脚本 - 将Python应用转换为EXE

chcp 65001 > nul
setlocal enabledelayedexpansion

echo.
echo ════════════════════════════════════════════════════════════════════════════
echo.
echo   【课程转Word工具 - 打包为EXE】
echo.
echo ════════════════════════════════════════════════════════════════════════════
echo.

REM 检查Python
echo [1/5] 检查Python环境...
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo ✗ 错误: 未找到Python
    pause
    exit /b 1
)
echo ✓ Python环境正常

REM 检查PyInstaller
echo.
echo [2/5] 检查PyInstaller...
python -m pip show pyinstaller > nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  未安装PyInstaller，正在安装...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo ✗ PyInstaller安装失败
        pause
        exit /b 1
    )
)
echo ✓ PyInstaller已就绪

REM 检查依赖
echo.
echo [3/5] 检查依赖...
pip install -r core\requirements.txt > nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  依赖安装可能有问题，继续打包...
) else (
    echo ✓ 依赖已安装
)

REM 清理旧的打包文件
echo.
echo [4/5] 清理旧的打包文件...
if exist "dist" rmdir /s /q dist > nul 2>&1
if exist "build" rmdir /s /q build > nul 2>&1
if exist "*.spec" del /q *.spec > nul 2>&1
echo ✓ 已清理

REM 执行打包
echo.
echo [5/5] 开始打包...
echo.

pyinstaller ^
    --onefile ^
    --windowed ^
    --name "课程转Word工具" ^
    --icon=NONE ^
    --add-data "course_template.dotx;." ^
    --hidden-import=docx ^
    --hidden-import=openai ^
    --hidden-import=requests ^
    --hidden-import=bs4 ^
    --hidden-import=tkinter ^
    --paths "core" ^
    --clean ^
    core\gui_app_v3.py

if %errorlevel% equ 0 (
    echo.
    echo ════════════════════════════════════════════════════════════════════════════
    echo ✓ 打包成功！
    echo ════════════════════════════════════════════════════════════════════════════
    echo.
    echo 生成的EXE文件位置:
    echo   dist\课程转Word工具.exe
    echo.
    echo 现在你可以:
    echo   1. 双击 dist\课程转Word工具.exe 运行程序
    echo   2. 将dist文件夹发送给其他用户（无需安装Python）
    echo.
    echo 注意:
    echo   - EXE文件较大（约200MB+），因为包含了所有依赖
    echo   - 第一次运行时较慢（需要解压依赖）
    echo   - 需要网络连接才能调用OpenAI API
    echo.
) else (
    echo.
    echo ════════════════════════════════════════════════════════════════════════════
    echo ✗ 打包失败！
    echo ════════════════════════════════════════════════════════════════════════════
    echo.
)

pause
