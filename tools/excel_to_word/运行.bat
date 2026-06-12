@echo off
chcp 65001 >nul
cd /d "%~dp0"

if "%~1"=="" (
    echo 请将Excel文件拖到此批处理文件上
    pause
    exit /b
)

"..\..\..venv\Scripts\python.exe" excel_to_word.py "%~1"
pause
