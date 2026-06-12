@echo off
chcp 65001 >nul
setlocal

set "SCRIPT_LOCAL=%~dp0course_task_docx_editor_v2.py"
set "SCRIPT_FALLBACK=d:\AI_Learning\Self-built document\tools\course_task_docx_editor_v2\course_task_docx_editor_v2.py"

if exist "%SCRIPT_LOCAL%" (
    set "SCRIPT=%SCRIPT_LOCAL%"
) else (
    if exist "%SCRIPT_FALLBACK%" (
        set "SCRIPT=%SCRIPT_FALLBACK%"
    ) else (
        echo 未找到 course_task_docx_editor_v2.py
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
