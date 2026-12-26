@echo off
title SentinelAI Windows 11 Live Agent
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows11_agent.ps1"
if errorlevel 1 (
    echo.
    echo [ERROR] Agent exited with code %errorlevel%.
    pause
)
