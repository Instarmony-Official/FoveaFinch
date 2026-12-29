@echo off
cd /d "%~dp0"
if not exist "skydive-preview.html" (
  echo Preview not found. See skydive_lab\README.md.
  exit /b 1
)
start "" "%CD%\skydive-preview.html"
