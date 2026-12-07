@echo off
setlocal
cd /d "%~dp0"
echo TaskFlow Windows build and desktop shortcut
echo Close all older TaskFlow windows before continuing.
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest -v
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name TaskFlow --icon taskflow.ico --add-data "taskflow.ico:." --collect-data customtkinter --collect-data babel --hidden-import babel.numbers --hidden-import plyer.platforms.win.notification --hidden-import pystray._win32 main.py
if errorlevel 1 goto fail
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Windows_Kurulum.ps1"
if errorlevel 1 goto fail
echo.
echo Success. Open TaskFlow from the desktop shortcut.
pause
exit /b 0
:fail
echo.
echo Build or installation failed. Read the error above.
pause
exit /b 1
