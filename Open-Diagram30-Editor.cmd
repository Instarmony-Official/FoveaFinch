@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (python -m diagram30_lab.open_editor) else (python -m diagram30_lab.open_editor --file "%~1")
