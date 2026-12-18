@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
if not exist "%ISAACSIM_PATH%\python.bat" (
  echo Set ISAACSIM_PATH to the Isaac Sim workstation folder.
  exit /b 1
)
set "check="
if /i "%~1"=="--check" set "check=--check"
"..\..\..\.venv\Scripts\python.exe" sr_model.py %*
if errorlevel 1 exit /b 1
call "%ISAACSIM_PATH%\python.bat" "%~dp0sr_drive.py" %check%
exit /b %errorlevel%
