@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PY=.venv\Scripts\python.exe"
if not exist "person2\frontend\dist\index.html" (
  echo Missing the built frontend. Extract the full ZIP or build it as described in README.md.
  goto fail
)
if exist "%PY%" goto install
if exist ".venv" (
  echo Found an incomplete .venv. Please use a fresh project folder.
  goto fail
)
where uv >nul 2>nul
if not errorlevel 1 (
  uv venv --python 3.12 .venv || goto fail
  goto install
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3.12 -m venv .venv || goto fail
  goto install
)
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>nul
if errorlevel 1 (
  echo Install 64-bit Python 3.12 with Python Launcher or install uv first.
  goto fail
)
python -m venv .venv || goto fail
:install
"%PY%" -c "import sys; assert sys.version_info[:2]==(3,12) and sys.maxsize > 2**32, 'Use Python 3.12 x64'" || goto fail
where uv >nul 2>nul
if not errorlevel 1 (
  uv pip install --python "%PY%" -r requirements-ai.txt || goto fail
) else (
  "%PY%" -m pip install -r requirements-ai.txt || goto fail
)
"%PY%" scripts\setup_model.py || goto fail
"%PY%" scripts\setup_ocr.py || goto fail
echo Ready. Install LibreOffice or ONLYOFFICE Desktop Editors for Office page rendering.
echo Run run-contracts.cmd for http://127.0.0.1:8020/app/
echo Run run-team.cmd for http://127.0.0.1:8018/app/
if /I not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo Setup failed. Check the message above and README.md before trying again.
if /I not "%~1"=="--no-pause" pause
exit /b 1
