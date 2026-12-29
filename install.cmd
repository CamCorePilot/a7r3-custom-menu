@echo off
chcp 65001 >nul
if not exist "%~dp0scripts\install.ps1" (echo 请先把压缩包全部解压出来，再双击里面的 install.cmd & pause & exit /b 1)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install.ps1" -Install
pause
