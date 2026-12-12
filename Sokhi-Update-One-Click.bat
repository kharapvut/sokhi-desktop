@echo off
setlocal
title Sokhi Update - one click (latest version)
echo ================================================
echo   Sokhi Desktop - one click update to LATEST
echo ================================================
echo.
echo BEFORE YOU CONTINUE:
echo   1. Close Sokhi fully if it is open
echo      (right-click the tray icon, then Quit).
echo      If Sokhi will not open at all, that is fine -
echo      just continue, this file does not need the app.
echo   2. This file must be in the SAME folder as
echo      Sokhi.exe and sokhi.py
echo   3. Your data folder, PIN and key will NOT be touched.
echo   4. If anything fails, NOTHING will be changed.
echo   5. Keep the _internal folder next to Sokhi.exe - do not delete it.
echo      If an old Sokhi is stuck, end it in Task Manager first.
echo.
pause
cd /d "%~dp0"
echo.
echo Downloading the latest Sokhi from GitHub...
echo (version and size are checked against manifest.json)
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $cb='?cb='+[DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); $m=Invoke-RestMethod -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/manifest.json'+$cb) -UseBasicParsing; $ver=[string]$m.version; $size=[int64]$m.size; $url=[string]$m.url; if(-not $ver -or $size -lt 500000 -or -not $url){ throw 'manifest incomplete' }; Write-Host ('Latest version on GitHub: v'+$ver+' ('+$size+' bytes)'); Invoke-WebRequest -Uri ($url+$cb) -OutFile 'sokhi_new.py' -UseBasicParsing; $got=(Get-Item 'sokhi_new.py').Length; if($got -ne $size){ throw ('size mismatch: got '+$got+', expected '+$size) }; $txt=[IO.File]::ReadAllText((Resolve-Path 'sokhi_new.py')); if($txt -notmatch ('APP_VERSION\s*=\s*\"'+[regex]::Escape($ver)+'\"')){ throw 'version marker mismatch' }; Invoke-WebRequest -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/sokhi_app.py'+$cb) -OutFile 'sokhi_app_new.py' -UseBasicParsing; if((Get-Item 'sokhi_app_new.py').Length -lt 10000){ throw 'launcher download too small' }; $lt=[IO.File]::ReadAllText((Resolve-Path 'sokhi_app_new.py')); if($lt -notmatch 'Sokhi App Launcher'){ throw 'launcher marker missing' }; Invoke-WebRequest -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/build-sokhi-exe.bat'+$cb) -OutFile 'build-sokhi-exe-new.bat' -UseBasicParsing; if((Get-Item 'build-sokhi-exe-new.bat').Length -lt 500){ throw 'build file too small' }; Set-Content -Path 'sokhi_update_version.txt' -Value $ver -Encoding ASCII; Write-Host 'Download verified OK.' } catch { Write-Host ('ERROR: '+$_.Exception.Message); exit 1 }"
if errorlevel 1 (
  echo.
  echo ERROR: Download or verification failed.
  echo Check your internet connection and run this file again.
  echo Nothing was changed.
  del sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat sokhi_update_version.txt 2>nul
  pause
  exit /b 1
)
set /p NEWVER=<sokhi_update_version.txt
del sokhi_update_version.txt 2>nul
where python >nul 2>nul
if not errorlevel 1 (
  python -m py_compile sokhi_new.py sokhi_app_new.py
  if errorlevel 1 (
    echo ERROR: Downloaded code failed the syntax check. Nothing was changed.
    del sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat 2>nul
    pause
    exit /b 1
  )
  echo Syntax check passed.
)
if not exist "backups\code" mkdir "backups\code"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set STAMP=%%i
if exist "sokhi.py" copy /Y "sokhi.py" "backups\code\sokhi-before-%STAMP%.py" >nul
if exist "sokhi_app.py" copy /Y "sokhi_app.py" "backups\code\sokhi_app-before-%STAMP%.py" >nul
if exist "build-sokhi-exe.bat" copy /Y "build-sokhi-exe.bat" "backups\code\build-sokhi-exe-before-%STAMP%.bat" >nul
copy /Y "sokhi_new.py" "sokhi.py" >nul
if errorlevel 1 (
  echo ERROR: Could not replace sokhi.py. Is Sokhi still running?
  echo Close Sokhi fully from the tray, then run this file again.
  pause
  exit /b 1
)
copy /Y "sokhi_app_new.py" "sokhi_app.py" >nul
copy /Y "build-sokhi-exe-new.bat" "build-sokhi-exe.bat" >nul
del sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat 2>nul
echo.
echo ================================================
echo   SUCCESS: Sokhi updated to v%NEWVER%
echo   Your data folder, PIN and key were not touched.
echo   Old files are backed up in backups\code
echo ================================================
echo.
echo NEXT STEP (needed once, because the launcher changed):
echo   Double-click build-sokhi-exe.bat in this folder.
echo   It rebuilds Sokhi.exe. Then open Sokhi from the
echo   Desktop icon.
echo.
choice /C YN /M "Run build-sokhi-exe.bat now"
if errorlevel 2 goto DONE
if exist "build-sokhi-exe.bat" call "build-sokhi-exe.bat"
:DONE
echo.
if not exist "_internal" echo NOTE: _internal folder not found - run build-sokhi-exe.bat to rebuild Sokhi.exe.
echo Finished. Now open Sokhi from the Desktop icon.
echo First open may be slow while Windows Defender scans - give it a minute.
pause
endlocal
