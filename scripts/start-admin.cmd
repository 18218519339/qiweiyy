@echo off
setlocal
if /i not "%~1"=="--skip-doctor" (
  call "%~dp0doctor.cmd" admin
  if errorlevel 1 exit /b 1
)
cd /d "%~dp0..\apps\admin-web"
npm.cmd run dev -- --host 127.0.0.1
