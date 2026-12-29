@echo off
setlocal
cd /d "%~dp0"
set "PATH=%CD%\.venv\Scripts;%PATH%"
if not exist ".venv\Scripts\python.exe" (
  echo See README.md to set up Python first.
  exit /b 1
)
if not exist "person2\frontend\dist\index.html" (
  pushd person2\frontend
  call npm ci --ignore-scripts --no-audit --no-fund || exit /b 1
  call npm run build || exit /b 1
  popd
)
if not defined DOCFORENSICS_PORT set "DOCFORENSICS_PORT=8018"
echo Open http://127.0.0.1:%DOCFORENSICS_PORT%/app/
".venv\Scripts\python.exe" -m uvicorn docforensics.api:app --host 127.0.0.1 --port "%DOCFORENSICS_PORT%"
