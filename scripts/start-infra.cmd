@echo off
setlocal
if /i not "%~1"=="--skip-doctor" (
  call "%~dp0doctor.cmd" infra
  if errorlevel 1 exit /b 1
)
cd /d "%~dp0..\infra"
docker compose up -d
if errorlevel 1 (
  echo.
  echo [ERROR] Docker Desktop is not ready. Please start Docker Desktop first.
  exit /b 1
)
echo.
echo [OK] PostgreSQL and Redis startup command completed.
