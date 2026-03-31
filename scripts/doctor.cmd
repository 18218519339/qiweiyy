@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=all"

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "ROOT_DIR=%%~fI"
set "API_DIR=%ROOT_DIR%\apps\api-server"
set "ADMIN_DIR=%ROOT_DIR%\apps\admin-web"
set "FAILURES=0"

if /i "%TARGET%"=="api" goto run_api
if /i "%TARGET%"=="admin" goto run_admin
if /i "%TARGET%"=="infra" goto run_infra
if /i "%TARGET%"=="all" goto run_all

echo [ERROR] Unknown doctor target: %TARGET%
echo         Supported targets: api, admin, infra, all
exit /b 1

:run_api
call :check_powershell_environment
call :check_command python Python
call :check_port_free 8000 API
goto finish

:run_admin
call :check_powershell_environment
call :check_command node Node.js
call :check_npm
call :check_port_free 5173 Admin
call :check_esbuild
goto finish

:run_infra
call :check_powershell_environment
call :check_command docker Docker
call :check_docker_engine
call :check_port_free 5432 PostgreSQL
call :check_port_free 6379 Redis
goto finish

:run_all
call :check_powershell_environment
call :check_command python Python
call :check_command node Node.js
call :check_npm
call :check_command docker Docker
call :check_docker_engine
call :check_port_free 8000 API
call :check_port_free 5173 Admin
call :check_port_free 5432 PostgreSQL
call :check_port_free 6379 Redis
call :check_esbuild
goto finish

:finish
echo.
if not "%FAILURES%"=="0" (
  echo [FAIL] Doctor found %FAILURES% blocking issue^(s^).
  exit /b 1
)
echo [OK] Doctor checks passed for %TARGET%.
exit /b 0

:check_powershell_environment
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%doctor.ps1" >nul
if errorlevel 1 (
  echo [ERROR] Current PowerShell session contains a Path/PATH conflict or another environment issue.
  echo         Open a fresh cmd.exe window, then run scripts\doctor.cmd or scripts\start-*.cmd there.
  set /a FAILURES+=1
) else (
  echo [OK] PowerShell environment check passed.
)
exit /b 0

:check_command
where %~1 >nul 2>&1
if errorlevel 1 (
  echo [ERROR] %~2 is not available on PATH.
  set /a FAILURES+=1
) else (
  echo [OK] %~2 is available.
)
exit /b 0

:check_npm
where npm.cmd >nul 2>&1
if errorlevel 1 (
  echo [ERROR] npm.cmd is not available on PATH.
  set /a FAILURES+=1
) else (
  echo [OK] npm.cmd is available.
)
exit /b 0

:check_docker_engine
docker info >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Docker Desktop is installed but the engine is not ready.
  echo         Start Docker Desktop first, then retry.
  set /a FAILURES+=1
) else (
  echo [OK] Docker Desktop engine is ready.
)
exit /b 0

:check_port_free
netstat -ano | findstr /R /C:":%~1 " >nul 2>&1
if errorlevel 1 (
  echo [OK] Port %~1 is available for %~2.
  exit /b 0
)
echo [ERROR] Port %~1 is already in use, so %~2 startup would fail.
set /a FAILURES+=1
exit /b 0

:check_esbuild
if not exist "%ADMIN_DIR%\node_modules" (
  echo [ERROR] Admin dependencies are missing. Run npm.cmd install in apps\admin-web first.
  set /a FAILURES+=1
  exit /b 0
)

set "ESBUILD_EXE="
for /f "delims=" %%I in ('where /r "%ADMIN_DIR%\node_modules\@esbuild" esbuild.exe 2^>nul') do (
  if not defined ESBUILD_EXE set "ESBUILD_EXE=%%I"
)

if defined ESBUILD_EXE (
  "!ESBUILD_EXE!" --version >nul 2>&1
  if errorlevel 1 (
    echo [ERROR] esbuild exists but cannot start directly.
    echo         Fix order: reinstall node_modules, clean npm cache, whitelist node/esbuild, then retry from a fresh cmd.exe window.
    set /a FAILURES+=1
  ) else (
    echo [OK] esbuild executable can start directly.
  )
  exit /b 0
)

if exist "%ADMIN_DIR%\node_modules\esbuild\bin\esbuild" (
  node "%ADMIN_DIR%\node_modules\esbuild\bin\esbuild" --version >nul 2>&1
  if errorlevel 1 (
    echo [ERROR] esbuild launcher is present but cannot run.
    echo         Fix order: reinstall node_modules, clean npm cache, whitelist node/esbuild, then retry from a fresh cmd.exe window.
    set /a FAILURES+=1
  ) else (
    echo [OK] esbuild launcher can run through node.
  )
  exit /b 0
)

echo [ERROR] esbuild is missing from apps\admin-web\node_modules.
echo         Run npm.cmd install in apps\admin-web first.
set /a FAILURES+=1
exit /b 0
