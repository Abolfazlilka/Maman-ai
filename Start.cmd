@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python maman.py
) else (
  py -3 maman.py
)
if errorlevel 1 pause
