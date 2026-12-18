@echo off
setlocal
cd /d "%~dp0"
if not defined ISAACSIM_PATH set "ISAACSIM_PATH=C:\isaacsim"
if not exist "%ISAACSIM_PATH%\python.bat" (
  echo Set ISAACSIM_PATH to the Isaac Sim workstation installation folder.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gravity.py
if errorlevel 1 (
  pause
  exit /b 1
)
call "%ISAACSIM_PATH%\python.bat" "%~dp0viewer.py" %*
if errorlevel 1 (
  pause
  exit /b 1
)
