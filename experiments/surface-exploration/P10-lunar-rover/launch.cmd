@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
if not exist "%ISAACSIM_PATH%\python.bat" (
  echo Set ISAACSIM_PATH to the Isaac Sim workstation installation folder.
  exit /b 1
)
"..\..\..\.venv\Scripts\python.exe" rover.py
if errorlevel 1 exit /b 1
call "%ISAACSIM_PATH%\python.bat" "%~dp0drive.py" %*
exit /b %errorlevel%
