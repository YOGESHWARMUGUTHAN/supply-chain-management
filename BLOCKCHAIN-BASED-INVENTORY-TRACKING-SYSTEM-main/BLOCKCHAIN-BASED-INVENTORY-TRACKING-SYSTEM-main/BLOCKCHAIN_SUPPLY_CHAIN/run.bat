
@echo off
setlocal EnableExtensions
title BLOCKCHAIN SUPPLY CHAIN - ChainTrace

REM ==================================================
REM BLOCKCHAIN_SUPPLY_CHAIN - WINDOWS LAUNCHER
REM ==================================================

cd /d "%~dp0"

echo.
echo ==================================================
echo       BLOCKCHAIN SUPPLY CHAIN - CHAINTRACE
echo ==================================================
echo.

REM 1. Check the required project files.
if not exist "app.py" (
    echo [ERROR] app.py was not found.
    echo Please save this launcher in the project root.
    goto :error
)

if not exist "database.py" (
    echo [ERROR] database.py was not found.
    goto :error
)

if not exist "blockchain.py" (
    echo [ERROR] blockchain.py was not found.
    goto :error
)

REM 2. Find a working Python installation.
set "PYTHON_CMD="

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=.venv\Scripts\python.exe"
)

if not defined PYTHON_CMD (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 --version >nul 2>&1
        if not errorlevel 1 (
            py -3 -m venv .venv
            if errorlevel 1 (
                echo [ERROR] Could not create the virtual environment.
                goto :error
            )
            set "PYTHON_CMD=.venv\Scripts\python.exe"
        )
    )
)

if not defined PYTHON_CMD (
    where python >nul 2>&1
    if not errorlevel 1 (
        python --version >nul 2>&1
        if not errorlevel 1 (
            python -m venv .venv
            if errorlevel 1 (
                echo [ERROR] Could not create the virtual environment.
                goto :error
            )
            set "PYTHON_CMD=.venv\Scripts\python.exe"
        )
    )
)

if not defined PYTHON_CMD (
    echo [ERROR] Python was not found.
    echo Install Python 3.11 or newer from python.org.
    echo Enable the Python launcher or PATH option during setup.
    goto :error
)

echo [OK] Python interpreter:
"%PYTHON_CMD%" --version

REM 3. Check dependency file.
if not exist "requirements.txt" (
    echo [ERROR] requirements.txt is missing.
    echo Create it with the project's required packages.
    goto :error
)

REM 4. Install or update declared dependencies.
echo.
echo [INFO] Checking and installing dependencies...
"%PYTHON_CMD%" -m pip --version >nul 2>&1

if errorlevel 1 (
    "%PYTHON_CMD%" -m ensurepip --upgrade
    if errorlevel 1 (
        echo [ERROR] pip could not be initialized.
        goto :error
    )
)

"%PYTHON_CMD%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    echo Check your internet connection and requirements.txt.
    goto :error
)

REM 5. Validate Python syntax before starting.
echo.
echo [INFO] Checking Python source files...
"%PYTHON_CMD%" -m py_compile app.py database.py blockchain.py
if errorlevel 1 (
    echo [ERROR] Python syntax check failed.
    echo Read the error above and fix the reported file.
    goto :error
)

REM 6. Launch the application.
echo.
echo ==================================================
echo [OK] Startup checks completed.
echo [INFO] Starting Flask application...
echo [INFO] Default local URL: http://127.0.0.1:5000
echo [INFO] Keep this window open while using ChainTrace.
echo [INFO] Press CTRL+C to stop the server.
echo ==================================================
echo.

start "" cmd /c "ping 127.0.0.1 -n 3 >nul & start http://127.0.0.1:5000/"

"%PYTHON_CMD%" app.py
set "APP_EXIT=%ERRORLEVEL%"

if not "%APP_EXIT%"=="0" (
    echo.
    echo [ERROR] Flask exited with code %APP_EXIT%.
    echo Review the traceback above.
    goto :error
)

echo.
echo [INFO] Flask application stopped.

endlocal
exit /b 0

:error
echo.
echo ==================================================
echo Startup failed. See the messages above.
echo ==================================================
echo.
pause
endlocal
exit /b 1
