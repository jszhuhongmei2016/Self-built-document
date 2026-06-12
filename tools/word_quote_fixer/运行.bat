@echo off
chcp 65001 >nul
setlocal

set "SCRIPT_LOCAL=%~dp0word_quote_fixer.py"
set "SCRIPT_FALLBACK=d:\AI_Learning\Self-built document\tools\word_quote_fixer\word_quote_fixer.py"

if exist "%SCRIPT_LOCAL%" (
    set "SCRIPT=%SCRIPT_LOCAL%"
) else (
    if exist "%SCRIPT_FALLBACK%" (
        set "SCRIPT=%SCRIPT_FALLBACK%"
    ) else (
        echo 未找到 word_quote_fixer.py
        echo 请确保工具目录存在：
        echo d:\AI_Learning\Self-built document\tools\word_quote_fixer\
        echo.
        echo 按任意键退出...
        pause >nul
        exit /b 1
    )
)

if "%~1"=="" (
    set "TARGET=%~dp0"
) else (
    set "TARGET=%*"
)

python "%SCRIPT%" %TARGET%

echo.
echo 处理完成，按任意键退出...
pause >nul
