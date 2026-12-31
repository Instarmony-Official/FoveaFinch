@echo off
cd /d "%~dp0"
if exist ".tools\miniwob-venv\Scripts\python.exe" (
  ".tools\miniwob-venv\Scripts\python.exe" -E -s -m foveafinch_visual %*
) else if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -E -s -m foveafinch_visual %*
) else (
  echo Visual Studio dependency environment not found. Run Setup-FoveaFinch-Visual.cmd first.
  exit /b 2
)
set "ff_status=%ERRORLEVEL%"
exit /b %ff_status%
