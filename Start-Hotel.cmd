@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist "requirements.txt" goto extract
if not exist "app\frontend\ui.py" goto extract

set "HOTEL_STATE=%LOCALAPPDATA%\GrandAstanaHotel"
if not exist "%HOTEL_STATE%\" mkdir "%HOTEL_STATE%" 2>nul
if not exist "%HOTEL_STATE%\" set "HOTEL_STATE=%TEMP%\GrandAstanaHotel"
if not exist "%HOTEL_STATE%\" mkdir "%HOTEL_STATE%" 2>nul
if not exist "%HOTEL_STATE%\" goto failed

set "HOTEL_PY="
for %%V in (314 313 312 311) do if not defined HOTEL_PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "HOTEL_PY=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if not defined HOTEL_PY for %%V in (314 313 312 311) do if not defined HOTEL_PY if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python%%V\python.exe" set "HOTEL_PY=%USERPROFILE%\AppData\Local\Programs\Python\Python%%V\python.exe"
if not defined HOTEL_PY for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "HOTEL_PY=%%I"
if not defined HOTEL_PY for /f "delims=" %%I in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "HOTEL_PY=%%I"
if not defined HOTEL_PY goto no_python

"%HOTEL_PY%" -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto no_python
set "HOTEL_GLOBAL_PY=%HOTEL_PY%"
if exist "%HOTEL_STATE%\venv\Scripts\python.exe" set "HOTEL_PY=%HOTEL_STATE%\venv\Scripts\python.exe"
call :check_deps
if not errorlevel 1 goto run
if /i "%~1"=="--check" goto versions
echo Installing missing dependencies. The first setup needs internet access.
if not exist "%HOTEL_STATE%\venv\Scripts\python.exe" (
    "%HOTEL_GLOBAL_PY%" -m venv "%HOTEL_STATE%\venv"
    if errorlevel 1 goto failed
)
set "HOTEL_PY=%HOTEL_STATE%\venv\Scripts\python.exe"
"%HOTEL_PY%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto failed

:run
if /i "%~1"=="--check" goto versions
"%HOTEL_PY%" -B "%~dp0start_hotel.py"
if errorlevel 1 goto failed
exit /b 0

:check_deps
"%HOTEL_PY%" -c "import fastapi, uvicorn, sqlmodel, jwt, multipart, dotenv, streamlit, requests, pandas, plotly, inspect; assert 'sort' in inspect.signature(streamlit.bar_chart).parameters" >nul 2>&1
exit /b %errorlevel%

:versions
echo Python: "%HOTEL_PY%"
echo Data folder: "%HOTEL_STATE%"
call :check_deps
set "HOTEL_CHECK=%errorlevel%"
if "%HOTEL_CHECK%"=="0" echo Required packages are installed.
if not "%HOTEL_CHECK%"=="0" echo Some required packages will be installed on the first normal run.
exit /b %HOTEL_CHECK%

:extract
echo Extract the entire ZIP into a folder first, then open Start-Hotel.cmd there.
goto failed

:no_python
echo Python 3.11 or newer was not found.
goto failed

:failed
echo See the error above for the startup step that failed.
pause
exit /b 1
