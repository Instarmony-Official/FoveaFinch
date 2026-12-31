@echo off
cd /d "%~dp0"
echo FoveaFinch Visual Studio: installs pinned prerequisites ONLY inside this folder.
echo Explicit network downloads from official PyPI and editor release archives; no high-level model/provider or browser installation.
python Install-FoveaFinch-Visual.py %*
set "ff_status=%ERRORLEVEL%"
if %ff_status% neq 0 echo Setup stopped. Inspect the message and local .visual-install receipt. No automatic retry.
exit /b %ff_status%
