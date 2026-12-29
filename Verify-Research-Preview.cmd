@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m sheetflow_lab.verify_evidence
) else if exist ".tools\miniwob-venv\Scripts\python.exe" (
  ".tools\miniwob-venv\Scripts\python.exe" -m sheetflow_lab.verify_evidence
) else (
  python -m sheetflow_lab.verify_evidence
)
if errorlevel 1 (
  echo Verification needs the local Python dependencies described in RESEARCH_PREVIEW_V03.md.
  exit /b 1
)
endlocal
