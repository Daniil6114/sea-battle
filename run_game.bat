@echo off
chcp 65001 >nul
cd /d "%~dp0"
py main.py
if errorlevel 1 (
    echo.
    echo Не удалось запустить игру командой py. Попробуйте выполнить: python main.py
    pause
)
