@echo off
rem MycoWave demo: double-click to start it on this computer. It finds a Python 3.10 or newer and runs
rem app\start_demo.py with it.
setlocal EnableExtensions
title MycoWave demo
cd /d "%~dp0"
if exist "app\start_demo.py" goto :find
echo.
echo   The app folder is not next to this file.
echo   Unzip the whole download first (right-click the zip, then Extract All),
echo   then double-click this file inside the unzipped folder.
echo.
pause
exit /b 1

:find
set "PYRUN="
call :try py -3
if not defined PYRUN call :try python
if not defined PYRUN call :try python3
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if not defined PYRUN call :tryfile "%%D\python.exe"
for %%P in ("%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "%USERPROFILE%\miniforge3" "%LOCALAPPDATA%\anaconda3" "%LOCALAPPDATA%\miniconda3" "%ProgramData%\anaconda3" "%ProgramData%\miniconda3" "C:\anaconda3" "C:\miniconda3") do if not defined PYRUN call :tryfile "%%~P\python.exe"
if defined PYRUN goto :run
echo.
echo   Python 3.10 or newer was not found on this computer.
echo   Install it from https://www.python.org/downloads/ - tick "Add python.exe to PATH" -
echo   then double-click this file again.
echo.
pause
exit /b 1

:run
%PYRUN% "app\start_demo.py" %*
if errorlevel 1 (
  echo.
  echo   The demo stopped with an error - see the messages above.
  echo.
  pause
)
exit /b

:try
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "PYRUN=%*"
exit /b 0

:tryfile
if not exist "%~1" exit /b 0
"%~1" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set PYRUN="%~1"
exit /b 0
