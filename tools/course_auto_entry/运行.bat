@echo off
chcp 65001 >nul
echo ====================================
echo  博雅云课堂 - 课程自动录入工具
echo ====================================
echo.

REM 检查是否拖拽了文件
if "%~1"=="" (
    echo 请将Word文档拖放到此批处理文件上！
    echo.
    echo 或在命令行中使用:
    echo   运行.bat "课程.docx" "资源文件夹路径"
    echo.
    pause
    exit /b
)

set "WORD_FILE=%~1"
set "RESOURCE_FOLDER=%~2"

echo Word文档: %WORD_FILE%
echo.

REM 如果没有提供资源文件夹，则提示用户输入
if "%RESOURCE_FOLDER%"=="" (
    echo 请输入资源文件夹路径（包含封面图片和视频文件）:
    set /p RESOURCE_FOLDER="路径: "
)

echo 资源文件夹: %RESOURCE_FOLDER%
echo.
echo 开始处理...
echo.

python course_auto_entry.py "%WORD_FILE%" "%RESOURCE_FOLDER%"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo 程序运行出错！
    pause
)
