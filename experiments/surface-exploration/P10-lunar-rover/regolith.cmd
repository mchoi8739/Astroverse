@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
set "check="
if /i "%~1"=="--check" set "check=--check"
"..\..\..\.venv\Scripts\python.exe" regolith.py %*
if errorlevel 1 exit /b 1
call "%ISAACSIM_PATH%\python.bat" "%~dp0collect.py" %check%
exit /b %errorlevel%
