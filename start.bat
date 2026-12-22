@echo off
rem Start Botswain. First run: makes a Python 3.12 virtual env in .venv and installs the app into it.
rem Later runs go straight to the app. Arguments are passed on, e.g.  start.bat --robot configs\robots\fake.yaml
rem To force a reinstall (e.g. after pulling new code that changes dependencies): delete .venv\.installed
setlocal
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"

if exist "%VENV_PY%" goto :install

echo [start] No .venv yet. Looking for Python 3.12...
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 (
    echo [start] Python 3.12 is not installed. Botswain needs Python 3.12.
    where winget >nul 2>&1
    if errorlevel 1 (
        echo [start] Install Python 3.12 from https://www.python.org/downloads/ and run start.bat again.
        goto :fail
    )
    choice /c YN /m "[start] Install Python 3.12 now with winget"
    if errorlevel 2 goto :fail
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    py -3.12 -c "import sys" >nul 2>&1
    if errorlevel 1 (
        echo [start] Python 3.12 still not found. Close this window, open a new one and run start.bat again.
        goto :fail
    )
)

echo [start] Creating .venv with Python 3.12...
py -3.12 -m venv .venv
if errorlevel 1 goto :fail

:install
if exist ".venv\.installed" goto :run
echo [start] Installing Botswain and its dependencies (first run only, takes a few minutes)...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :fail
"%VENV_PY%" -m pip install -e ".[dev,hand]"
if errorlevel 1 goto :fail
rem pandas is imported by the Datasets page but not listed in pyproject.toml yet
"%VENV_PY%" -m pip install pandas
if errorlevel 1 goto :fail
echo installed> ".venv\.installed"

:run
echo [start] Starting Botswain...
"%VENV_PY%" -m botswain %*
if errorlevel 1 (
    echo.
    echo [start] Botswain exited with an error. See the messages above, or logs\botswain.log.
    pause
)
exit /b %errorlevel%

:fail
echo.
echo [start] Setup did not finish. See the messages above.
pause
exit /b 1
