@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
set "py=..\..\..\.venv\Scripts\python.exe"
"%py%" lunar_look.py
if "%errorlevel%"=="42" goto record
if errorlevel 1 exit /b 1
goto render
:record
call regolith.cmd --check
if errorlevel 1 exit /b 1
"%py%" lunar_look.py
if errorlevel 1 exit /b 1
:render
call "%ISAACSIM_PATH%\python.bat" "%~dp0lunar_view.py" %*
exit /b %errorlevel%
