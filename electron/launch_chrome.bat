@echo off
setlocal enableextensions enabledelayedexpansion

rem Launch Chrome with remote debugging enabled for TradingView monitoring

set "PORT=9222"
set "PROFILE_DIR=%USERPROFILE%\AppData\Local\chrome-trading-profile"
set "CHROME_PRIMARY=C:\Program Files\Google\Chrome\Application\chrome.exe"
set "CHROME_SECONDARY=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
set "CHROME_EXE="

if exist "%CHROME_PRIMARY%" set "CHROME_EXE=%CHROME_PRIMARY%"
if not defined CHROME_EXE if exist "%CHROME_SECONDARY%" set "CHROME_EXE=%CHROME_SECONDARY%"
if not defined CHROME_EXE (
    echo Chrome executable not found. Please install Chrome or update launch_chrome.bat with the correct path.
    exit /b 1
)

echo Launching Chrome with remote debugging...
echo   Port: %PORT%
echo   Profile: %PROFILE_DIR%
echo.

if not exist "%PROFILE_DIR%" (
    echo Creating new Chrome profile for trading...
    echo   This profile will persist between sessions
    echo   Log into TradingView once and it will stay logged in
    mkdir "%PROFILE_DIR%"
    echo.
)

call :IsPortListening %PORT%
if not errorlevel 1 (
    echo Chrome debugging already running on port %PORT%.
    echo.
    exit /b 0
)

echo Starting Chrome with persistent profile...
echo.

start "TradingView Chrome" "%CHROME_EXE%" ^
  --remote-debugging-port=%PORT% ^
  --user-data-dir="%PROFILE_DIR%" ^
  --disable-web-security ^
  --disable-features=IsolateOrigins,site-per-process ^
  https://www.tradingview.com/chart/

if errorlevel 1 (
    echo Failed to launch Chrome.
    exit /b 1
)

echo Chrome launch command issued.
echo.
echo Waiting for debugging port to become available...

set "MAX_WAIT=10"
for /l %%I in (1,1,%MAX_WAIT%) do (
    call :IsPortListening %PORT%
    if not errorlevel 1 (
        echo Chrome debugging active on port %PORT%!
        echo.
        if not exist "%PROFILE_DIR%\.logged-in" (
            echo First-time setup:
            echo   1. Log into TradingView in the Chrome window
            echo   2. Navigate to a trading chart
            echo   3. Your login will be saved for future sessions
            echo.
        )
        echo You can now run: npm start
        echo.
        exit /b 0
    )
    echo   Checking... (%%I/%MAX_WAIT%)
    timeout /t 1 >nul
)

echo.
echo Chrome debugging port did not become available.
echo Chrome may have failed to start with debugging enabled.
echo.
echo Troubleshooting:
echo   1. Close all Chrome windows and run this script again

echo   2. Check if another process is using port %PORT%:
echo      netstat -ano ^| findstr :%PORT%
echo.
exit /b 1

:IsPortListening
    netstat -ano | findstr /r /c:":%1 .*LISTENING" >nul 2>&1
    if not errorlevel 1 exit /b 0
    exit /b 1
