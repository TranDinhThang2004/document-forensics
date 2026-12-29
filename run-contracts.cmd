@echo off
setlocal
set "DOCFORENSICS_CLASSIFIER=v2"
set "DOCFORENSICS_PORT=8020"
call "%~dp0run-team.cmd"
exit /b %errorlevel%
