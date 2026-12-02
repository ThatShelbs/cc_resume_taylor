@echo off
rem Puts a Job Taylor icon on your desktop.
cd /d "%~dp0..\.."
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\windows\create_desktop_shortcut.ps1"
echo.
pause
