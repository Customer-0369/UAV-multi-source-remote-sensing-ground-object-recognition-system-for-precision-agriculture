@echo off
chcp 65001 >nul
color 0A
title Agriculture UAV Remote Sensing System - Service Launcher

echo.
echo ========================================
echo   Agriculture System - Service Launcher
echo ========================================
echo.
echo [%time%] Starting services...
echo.

:: Set project paths (using current directory)
set CURRENT_DIR=%~dp0
set BACKEND_PATH=%CURRENT_DIR%backend
set FRONTEND_PATH=%CURRENT_DIR%frontend

:: Check if paths exist
if not exist "%BACKEND_PATH%" (
    echo [ERROR] Backend path not found: %BACKEND_PATH%
    pause
    exit /b 1
)

if not exist "%FRONTEND_PATH%" (
    echo [ERROR] Frontend path not found: %FRONTEND_PATH%
    pause
    exit /b 1
)

:: Start backend service
echo [%time%] Starting backend service (FastAPI)...
start "Backend Service - FastAPI" cmd /k "cd /d %BACKEND_PATH% && python main.py"
timeout /t 3 /nobreak >nul

:: Start frontend service
echo [%time%] Starting frontend service (Vue3 + Vite)...
start "Frontend Service - Vue3" cmd /k "cd /d %FRONTEND_PATH% && npm run dev"
timeout /t 5 /nobreak >nul

:: Wait for services to start
echo.
echo [%time%] Waiting for services to complete startup...
timeout /t 8 /nobreak >nul

:: Display access links
cls
color 0B
echo.
echo ========================================
echo   Services Started Successfully!
echo ========================================
echo.
echo +-------------------------------------+
echo ^|  Frontend Service (Vue3)            ^|
echo +-------------------------------------+
echo ^|  Local:   http://localhost:5173     ^|
echo ^|  Network: http://192.168.29.85:5173 ^|
echo +-------------------------------------+
echo.
echo +-------------------------------------+
echo ^|  Backend Service (FastAPI)          ^|
echo +-------------------------------------+
echo ^|  Admin:   http://localhost:8000     ^|
echo ^|  API Doc: http://localhost:8000/docs^|
echo ^|  Health:  http://localhost:8000/health-page^|
echo +-------------------------------------+
echo.
echo +-------------------------------------+
echo ^|  Login Credentials                  ^|
echo +-------------------------------------+
echo ^|  Username: admin                    ^|
echo ^|  Password: admin123                 ^|
echo +-------------------------------------+
echo.
echo ========================================
echo   Important Notes
echo ========================================
echo.
echo  * Frontend and backend services are running in separate windows
echo  * Keep those windows open to maintain services
echo  * Closing windows will stop the corresponding service
echo  * Press Ctrl+C to stop a service
echo.
echo ========================================
echo.

:: Ask if auto-open browser
set /p OPEN_BROWSER="Auto-open browser? (Y/N): "
if /i "%OPEN_BROWSER%"=="Y" (
    echo.
    echo [%time%] Opening browser...
    timeout /t 2 /nobreak >nul
    start http://localhost:5173
    start http://localhost:8000
    echo [%time%] Browser opened
)

echo.
echo Press any key to exit launcher (services will continue running)...
pause >nul
