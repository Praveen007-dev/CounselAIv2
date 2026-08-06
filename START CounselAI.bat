@echo off
title CounselAI Launcher
echo.
echo  Starting CounselAI...
echo.

:: Check if PowerShell is available
where powershell >nul 2>&1
if %errorlevel% neq 0 (
    echo  ERROR: PowerShell not found. Please install PowerShell.
    pause
    exit /b 1
)

:: Run the launcher script with bypassed execution policy
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"

if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Something went wrong. See message above.
    echo  Press any key to close...
    pause >nul
)
