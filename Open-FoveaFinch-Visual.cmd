@echo off
cd /d "%~dp0"
if exist ".tools\miniwob-venv\Scripts\python.exe" (
  ".tools\miniwob-venv\Scripts\python.exe" -m foveafinch_visual %*
) else if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m foveafinch_visual %*
) else (
  python -m foveafinch_visual %*
)
pause
