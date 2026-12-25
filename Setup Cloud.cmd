@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" setup_cloud.py
) else (
  python setup_cloud.py
)
pause
