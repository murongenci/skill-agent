@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" goto deps
py -3.12 -m venv .venv 2>nul && goto deps
py -3.11 -m venv .venv 2>nul && goto deps
python -c "import sys;sys.exit(sys.version_info[:2] not in [(3,11),(3,12)])" && python -m venv .venv && goto deps
echo Install Python 3.12 from python.org and try again.
goto fail
:deps
".venv\Scripts\python.exe" -c "import win32api,win32gui,win32com.client,yaml,tomllib;from PyQt5.QtWidgets import QApplication" 2>nul && goto launch
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
:launch
start "" ".venv\Scripts\pythonw.exe" "manager.py"
exit /b 0
:fail
pause
exit /b 1
