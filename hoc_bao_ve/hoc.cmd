@echo off
setlocal
pushd "%~dp0.."
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "BAI="
for %%N in (01 02 03 04 05 06 07 08 09 10 11 12 13 14) do if "%%N"=="%~1" set "BAI=%%N"
if not defined BAI (
  echo Chon bai tu 01 den 14. Vi du hoc.cmd 01
  popd
  exit /b 2
)
".venv\Scripts\python.exe" -m hoc_bao_ve.bai_%BAI%
set "KQ=%ERRORLEVEL%"
popd
exit /b %KQ%
