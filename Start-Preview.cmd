@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\pythonw.exe" (
    start "" "runtime\pythonw.exe" "runtime\clock.py"
    exit /b
)
if not exist ".venv-win\Scripts\python.exe" (
    py -3.12 -m venv .venv-win
    if errorlevel 1 goto failed
)
".venv-win\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
start "" ".venv-win\Scripts\pythonw.exe" "clock.py"
exit /b
:failed
echo Setup failed. Check that 64-bit Python 3.12 and its Windows launcher are installed.
pause
exit /b 1
