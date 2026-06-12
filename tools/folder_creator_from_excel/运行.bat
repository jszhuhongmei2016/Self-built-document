@echo off
chcp 65001 > nul
cd /d "%~dp0"
setlocal

:: 查找Python环境
set PYTHON_EXE=
if exist "..\..\..\.venv\Scripts\python.exe" (
    set PYTHON_EXE=..\..\..\.venv\Scripts\python.exe
) else if exist "..\..\.venv\Scripts\python.exe" (
    set PYTHON_EXE=..\..\.venv\Scripts\python.exe
) else (
    set PYTHON_EXE=python
)

"%PYTHON_EXE%" folder_creator.py %1
if errorlevel 1 (
    echo.
    echo 错误：运行失败，请检查Python环境
    echo.
)
pause
