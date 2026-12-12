@echo off
setlocal
title Sokhi Update - one click
echo ================================================
echo   Sokhi Desktop - one click update to v2.2.1
echo ================================================
echo.
echo BEFORE YOU CONTINUE:
echo   1. Close Sokhi fully (right-click tray icon, then Quit).
echo   2. Put this file in the SAME folder as Sokhi.exe and sokhi.py
echo      (for example S:\AI\Sokhi\sokhi-desktop)
echo   3. Your data folder will NOT be touched.
echo.
pause
cd /d "%~dp0"
if not exist "sokhi.py" (
  echo ERROR: sokhi.py not found in this folder.
  echo Move this file next to Sokhi.exe and sokhi.py, then run again.
  pause
  exit /b 1
)
echo Downloading new sokhi.py from GitHub...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/sokhi.py' -OutFile 'sokhi_new.py' -UseBasicParsing } catch { exit 1 }"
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
findstr /C:"APP_VERSION" sokhi_new.py >nul
if errorlevel 1 (
  echo ERROR: Downloaded file is not Sokhi. Nothing was changed.
  del sokhi_new.py
  pause
  exit /b 1
)
if not exist "backups\code" mkdir "backups\code"
copy /Y "sokhi.py" "backups\code\sokhi-before-2.2.1.py" >nul
copy /Y "sokhi_new.py" "sokhi.py" >nul
if errorlevel 1 (
  echo ERROR: Could not replace sokhi.py. Is Sokhi still running?
  echo Close Sokhi fully from the tray, then run this file again.
  pause
  exit /b 1
)
del sokhi_new.py
echo.
echo SUCCESS: Sokhi is updated to v2.2.1.
echo Old file backup: backups\code\sokhi-before-2.2.1.py
echo Your data folder was not touched.
echo Now open Sokhi.exe again. It should show version 2.2.1.
echo.
pause
endlocal
