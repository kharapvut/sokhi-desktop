@echo off
setlocal
title Sokhi Update v2.6.0 - one click
echo ================================================
echo   Sokhi Desktop - one click update to v2.6.0
echo   Sub-agent team + faster opening
echo ================================================
echo.
echo BEFORE YOU CONTINUE:
echo   1. Close Sokhi fully (right-click tray icon, then Quit).
echo   2. Put this file in the SAME folder as Sokhi.exe and sokhi.py
echo   3. Your data folder, PIN and key will NOT be touched.
echo.
pause
cd /d "%~dp0"
if not exist "sokhi.py" (
  echo ERROR: sokhi.py not found in this folder.
  echo Move this file next to Sokhi.exe and sokhi.py, then run again.
  pause
  exit /b 1
)
echo Downloading new files from GitHub...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/sokhi.py' -OutFile 'sokhi_new.py' -UseBasicParsing; Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/sokhi_app.py' -OutFile 'sokhi_app_new.py' -UseBasicParsing; Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/build-sokhi-exe.bat' -OutFile 'build-sokhi-exe-new.bat' -UseBasicParsing } catch { exit 1 }"
if errorlevel 1 (
  echo ERROR: Download failed. Check your internet and try again.
  echo Nothing was changed.
  pause
  exit /b 1
)
for %%A in (sokhi_new.py) do set NEWSIZE=%%~zA
if %NEWSIZE% LSS 500000 (
  echo ERROR: Downloaded file looks too small. Nothing was changed.
  del sokhi_new.py
  pause
  exit /b 1
)
findstr /C:"2.6.0" sokhi_new.py >nul
if errorlevel 1 (
  echo ERROR: Downloaded file is not v2.6.0. Nothing was changed.
  del sokhi_new.py
  pause
  exit /b 1
)
if not exist "backups\code" mkdir "backups\code"
copy /Y "sokhi.py" "backups\code\sokhi-before-2.6.0.py" >nul
if exist "sokhi_app.py" copy /Y "sokhi_app.py" "backups\code\sokhi_app-before-2.6.0.py" >nul
copy /Y "sokhi_new.py" "sokhi.py" >nul
if errorlevel 1 (
  echo ERROR: Could not replace sokhi.py. Is Sokhi still running?
  echo Close Sokhi fully from the tray, then run this file again.
  pause
  exit /b 1
)
copy /Y "sokhi_app_new.py" "sokhi_app.py" >nul
copy /Y "build-sokhi-exe-new.bat" "build-sokhi-exe.bat" >nul
del sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat
echo.
echo SUCCESS: Sokhi files updated to v2.6.0.
echo Your data folder was not touched.
echo.
echo IMPORTANT for the faster opening + mic fix:
echo   Now double-click build-sokhi-exe.bat ONCE.
echo   It rebuilds Sokhi.exe with the fast-open window + mic fix.
echo   Then open Sokhi from the Desktop icon.
echo.
pause
endlocal
