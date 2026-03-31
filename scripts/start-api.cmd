@echo off
setlocal
if /i not "%~1"=="--skip-doctor" (
  call "%~dp0doctor.cmd" api
  if errorlevel 1 exit /b 1
)
cd /d "%~dp0..\apps\api-server"
python -m uvicorn app.main:app --reload
