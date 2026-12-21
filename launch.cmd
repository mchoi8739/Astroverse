@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="Mission" goto mission
if /i "%~1"=="Galaxy" goto galaxy
if /i "%~1"=="Fines" goto fines
if /i "%~1"=="Talon" goto talon
if /i "%~1"=="Survey" goto survey
if /i "%~1"=="Hybrid" goto hybrid
if /i "%~1"=="Fingers" goto fingers
if /i "%~1"=="Scoops" goto scoops
if /i "%~1"=="Lunar" goto lunar
if /i "%~1"=="Regolith" goto regolith
if /i "%~1"=="SR" goto sr
if /i "%~1"=="Rover" goto rover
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
exit /b 0

:rover
call "%~dp0experiments\surface-exploration\P10-lunar-rover\launch.cmd" %2
exit /b %errorlevel%

:sr
call "%~dp0experiments\surface-exploration\P10-lunar-rover\sample-return.cmd" %2 %3 %4
exit /b %errorlevel%

:regolith
call "%~dp0experiments\surface-exploration\P10-lunar-rover\regolith.cmd" %2 %3 %4
exit /b %errorlevel%

:lunar
call "%~dp0experiments\surface-exploration\P10-lunar-rover\lunar.cmd" %2
exit /b %errorlevel%

:scoops
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\scoops.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:fingers
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\scoops.py" --fingers %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:hybrid
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\hybrid.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:survey
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\survey.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:talon
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\talon_study.py" %*
exit /b %errorlevel%

:fines
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\fines.py" %2
exit /b %errorlevel%

:mission
".venv\Scripts\python.exe" -B "experiments\surface-exploration\P10-lunar-rover\sortie.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:galaxy
if /i "%~2"=="gas" goto galaxy_gas
".venv\Scripts\python.exe" -B "experiments\particle-dynamics\P07-galaxy-collision\galaxy.py" %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:galaxy_gas
".venv\Scripts\python.exe" -B "experiments\particle-dynamics\P07-galaxy-collision\starburst.py" %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%
