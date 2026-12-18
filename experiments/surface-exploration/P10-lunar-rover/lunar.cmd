@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
if not exist "..\..\..\out\Regolith-replay.usdc" (
  call regolith.cmd --check
  if errorlevel 1 exit /b 1
)
if /i "%~1"=="--video" if exist "..\..\..\out\Lunar.usdc" goto render
"..\..\..\.venv\Scripts\python.exe" lunar_look.py
if errorlevel 1 exit /b 1
:render
call "%ISAACSIM_PATH%\python.bat" "%~dp0lunar_view.py" %*
exit /b %errorlevel%
