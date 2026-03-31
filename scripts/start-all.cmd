@echo off
setlocal

call "%~dp0doctor.cmd" all
if errorlevel 1 exit /b 1

call "%~dp0start-infra.cmd" --skip-doctor
if errorlevel 1 exit /b 1

start "Project Foundation API" cmd /k "%~dp0start-api.cmd --skip-doctor"
start "Project Foundation Admin" cmd /k "%~dp0start-admin.cmd --skip-doctor"

echo.
echo [OK] Doctor checks passed, infra started, and API/Admin windows were opened.
