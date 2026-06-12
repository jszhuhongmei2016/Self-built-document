@echo off
chcp 65001 >nul
cd /d "%~dp0"
python course_docx_formatter.py
pause
