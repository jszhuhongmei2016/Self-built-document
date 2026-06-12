@echo off
chcp 65001 >nul
cd /d "%~dp0"

if "%~1"=="" (
    echo 请将图片文件夹拖到此批处理文件上
    pause
    exit /b
)

"..\..\..venv\Scripts\python.exe" image_resize.py "%~1"
