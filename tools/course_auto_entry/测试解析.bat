@echo off
chcp 65001 >nul
echo ====================================
echo  Word文档解析测试工具
echo ====================================
echo.

if "%~1"=="" (
    echo 请将Word文档拖放到此批处理文件上！
    echo.
    pause
    exit /b
)

set "WORD_FILE=%~1"

echo 正在解析: %WORD_FILE%
echo.

python word_parser.py "%WORD_FILE%"

echo.
pause
