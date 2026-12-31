@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto check
where py >nul 2>&1
if errorlevel 1 (
  python -m venv .venv
) else (
  py -3 -m venv .venv
)
if errorlevel 1 goto failed
:check
".venv\Scripts\python.exe" -c "from PySide6.QtWidgets import QApplication" 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import maman.app, maman.platform.windows" || goto failed
start "" ".venv\Scripts\pythonw.exe" run.py
exit /b
:failed
echo Check your Python installation and connection.
pause
exit /b 1
