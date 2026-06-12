@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo   动态绘本提示词生成工具
echo ========================================
echo.
python picture_book_prompt.py
pause
