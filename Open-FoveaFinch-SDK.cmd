@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if exist ".tools\miniwob-venv\Scripts\python.exe" set "PY=.tools\miniwob-venv\Scripts\python.exe"
"%PY%" -m foveafinch_sdk %*
if errorlevel 1 (
 echo FoveaFinch stopped with an error. See diagram SDK quickstart for dependencies and verified draw.io package.
 pause
)
