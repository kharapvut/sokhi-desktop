@echo off
setlocal EnableExtensions
title Sokhi Update - one click (v2.12 safe update)
cd /d "%~dp0"
echo ================================================
echo   Sokhi Desktop - one click update to LATEST
echo   Safe update: verified download, verified build,
echo   automatic rollback if anything fails.
echo ================================================
echo.
echo BEFORE YOU CONTINUE:
echo   1. Close Sokhi fully if it is open
echo      (right-click the tray icon, then Quit).
echo      If Sokhi is frozen or Not Responding, open
echo      Task Manager and end Sokhi.exe.
echo      If Sokhi will not open at all, that is fine -
echo      just continue, this file does not need the app.
echo   2. This file must be in the SAME folder as
echo      Sokhi.exe and sokhi.py
echo   3. Your data folder, PIN and key will NOT be touched.
echo   4. If anything fails, your old files are restored
echo      from backup and you will see FAILED with the reason.
echo   5. Keep the _internal folder next to Sokhi.exe - do not delete it.
echo.
pause
set "FAIL_CODE=1"
set "FAIL_TEXT=Unknown error."
set "REPLACED=0"
set "HAD_SOKHI=0"
set "HAD_APP=0"
set "HAD_BUILD=0"
set "PYCMD="
where python >nul 2>nul
if not errorlevel 1 set "PYCMD=python"
if defined PYCMD goto PY_OK
where py >nul 2>nul
if not errorlevel 1 set "PYCMD=py -3"
if defined PYCMD goto PY_OK
set "FAIL_CODE=16"
set "FAIL_TEXT=PYTHON MISSING - Python was not found, so Sokhi.exe cannot be rebuilt. Nothing was changed. Install Python from https://www.python.org/downloads/ and tick 'Add python.exe to PATH', then run this file again."
goto FINAL_FAIL
:PY_OK
tasklist /FI "IMAGENAME eq Sokhi.exe" 2>nul | find /I "Sokhi.exe" >nul
if errorlevel 1 goto NOT_RUNNING
set "FAIL_CODE=15"
set "FAIL_TEXT=EXE LOCKED - Sokhi.exe is still running, so nothing was changed. Close Sokhi from the tray. If it is frozen or Not Responding, end Sokhi.exe in Task Manager, then run this file again."
goto FINAL_FAIL
:NOT_RUNNING
echo.
echo Step 1 of 4: Downloading the latest Sokhi from GitHub...
echo (version and size are checked against manifest.json)
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $cb='?cb='+[DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); $m=Invoke-RestMethod -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/manifest.json'+$cb) -UseBasicParsing; $ver=[string]$m.version; $size=[int64]$m.size; $url=[string]$m.url; if (-not $ver -or $size -lt 500000 -or -not $url) { throw 'manifest incomplete' }; if ($url -notmatch '^https://') { throw 'manifest url is not https' }; Write-Host ('Latest version on GitHub: v'+$ver+' ('+$size+' bytes)'); Invoke-WebRequest -Uri ($url+$cb) -OutFile 'sokhi_new.py' -UseBasicParsing; $got=(Get-Item 'sokhi_new.py').Length; if ($got -ne $size) { throw ('size mismatch: got '+$got+', expected '+$size) }; $txt=[IO.File]::ReadAllText((Resolve-Path 'sokhi_new.py')); if ($txt -notmatch ('APP_VERSION\s*=\s*\"'+[regex]::Escape($ver)+'\"')) { throw 'version marker mismatch' }; if (($m.PSObject.Properties.Name -contains 'sha256') -and $m.sha256) { $hash=(Get-FileHash 'sokhi_new.py' -Algorithm SHA256).Hash; if ($hash -ne ([string]$m.sha256).ToUpper()) { throw 'sha256 mismatch' } }; Invoke-WebRequest -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/sokhi_app.py'+$cb) -OutFile 'sokhi_app_new.py' -UseBasicParsing; if ((Get-Item 'sokhi_app_new.py').Length -lt 10000) { throw 'launcher download too small' }; $lt=[IO.File]::ReadAllText((Resolve-Path 'sokhi_app_new.py')); if ($lt -notmatch 'Sokhi App Launcher') { throw 'launcher marker missing' }; Invoke-WebRequest -Uri ('https://raw.githubusercontent.com/kharapvut/sokhi-desktop/main/build-sokhi-exe.bat'+$cb) -OutFile 'build-sokhi-exe-new.bat' -UseBasicParsing; if ((Get-Item 'build-sokhi-exe-new.bat').Length -lt 500) { throw 'build file too small' }; $bt=[IO.File]::ReadAllText((Resolve-Path 'build-sokhi-exe-new.bat')); if ($bt -notmatch 'PyInstaller') { throw 'build file marker missing' }; $bt=$bt.Replace([string][char]13,'').Replace([string][char]10,([string][char]13+[string][char]10)); [IO.File]::WriteAllText((Join-Path (Get-Location) 'build-sokhi-exe-new.bat'), $bt, [Text.Encoding]::ASCII); Set-Content -Path 'sokhi_update_version.txt' -Value $ver -Encoding ASCII; Write-Host 'Download verified OK: version and size match manifest.json.' } catch { Write-Host ('ERROR: '+$_.Exception.Message); exit 1 }"
if not errorlevel 1 goto DOWNLOAD_OK
set "FAIL_CODE=10"
set "FAIL_TEXT=DOWNLOAD - the download or its version/size check failed. Nothing was changed. Check your internet connection and run this file again."
goto FINAL_FAIL
:DOWNLOAD_OK
set /p NEWVER=<sokhi_update_version.txt
del /q sokhi_update_version.txt >nul 2>nul
if defined NEWVER goto VERSION_OK
set "FAIL_CODE=10"
set "FAIL_TEXT=DOWNLOAD - the downloaded version could not be read. Nothing was changed. Run this file again."
goto FINAL_FAIL
:VERSION_OK
%PYCMD% -m py_compile sokhi_new.py sokhi_app_new.py
if not errorlevel 1 goto SYNTAX_OK
set "FAIL_CODE=11"
set "FAIL_TEXT=DOWNLOAD - the downloaded code failed the syntax check. Nothing was changed. Run this file again."
goto FINAL_FAIL
:SYNTAX_OK
echo Syntax check passed.
echo.
echo Step 2 of 4: Backing up your current files...
if not exist "backups\code" mkdir "backups\code"
if exist "backups\code" goto BACKUP_DIR_OK
set "FAIL_CODE=12"
set "FAIL_TEXT=BACKUP - the backups\code folder could not be created, so nothing was replaced. Check free disk space and folder permission, then run this file again."
goto FINAL_FAIL
:BACKUP_DIR_OK
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%i"
if not defined STAMP set "STAMP=%RANDOM%-%RANDOM%"
set "BAK_SOKHI=backups\code\sokhi-before-%STAMP%.py"
set "BAK_APP=backups\code\sokhi_app-before-%STAMP%.py"
set "BAK_BUILD=backups\code\build-sokhi-exe-before-%STAMP%.bat"
if exist "sokhi.py" set "HAD_SOKHI=1"
if exist "sokhi_app.py" set "HAD_APP=1"
if exist "build-sokhi-exe.bat" set "HAD_BUILD=1"
if "%HAD_SOKHI%"=="0" goto SKIP_BAK_SOKHI
copy /Y "sokhi.py" "%BAK_SOKHI%" >nul
if errorlevel 1 goto BACKUP_FAIL
if not exist "%BAK_SOKHI%" goto BACKUP_FAIL
:SKIP_BAK_SOKHI
if "%HAD_APP%"=="0" goto SKIP_BAK_APP
copy /Y "sokhi_app.py" "%BAK_APP%" >nul
if errorlevel 1 goto BACKUP_FAIL
if not exist "%BAK_APP%" goto BACKUP_FAIL
:SKIP_BAK_APP
if "%HAD_BUILD%"=="0" goto SKIP_BAK_BUILD
copy /Y "build-sokhi-exe.bat" "%BAK_BUILD%" >nul
if errorlevel 1 goto BACKUP_FAIL
if not exist "%BAK_BUILD%" goto BACKUP_FAIL
:SKIP_BAK_BUILD
echo Backup saved in backups\code with stamp %STAMP%.
echo.
echo Step 3 of 4: Installing the new code files...
set "REPLACED=1"
copy /Y "sokhi_new.py" "sokhi.py" >nul
if errorlevel 1 goto REPLACE_FAIL
copy /Y "sokhi_app_new.py" "sokhi_app.py" >nul
if errorlevel 1 goto REPLACE_FAIL
copy /Y "build-sokhi-exe-new.bat" "build-sokhi-exe.bat" >nul
if errorlevel 1 goto REPLACE_FAIL
del /q sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat >nul 2>nul
echo Code files updated to v%NEWVER%. Sokhi.exe is not rebuilt yet.
echo.
echo Step 4 of 4: Rebuilding Sokhi.exe and verifying it...
echo This is needed so the new code actually runs.
choice /C YN /M "Run build-sokhi-exe.bat now (recommended)"
if errorlevel 2 goto BUILD_PENDING
if exist "build-sokhi-exe.bat" goto BUILD_FILE_OK
set "FAIL_CODE=14"
set "FAIL_TEXT=BUILD - build-sokhi-exe.bat is missing, so Sokhi.exe was not rebuilt."
goto FINAL_FAIL
:BUILD_FILE_OK
powershell -NoProfile -Command "[DateTime]::Now.Ticks | Set-Content -Path 'sokhi_build_start.txt' -Encoding ASCII"
if errorlevel 1 goto VERIFY_TOOL_FAIL
set /p BUILD_START_TICKS=<sokhi_build_start.txt
del /q sokhi_build_start.txt >nul 2>nul
if defined BUILD_START_TICKS goto TICKS_OK
goto VERIFY_TOOL_FAIL
:TICKS_OK
call "build-sokhi-exe.bat" --no-pause
set "BUILD_RC=%ERRORLEVEL%"
if "%BUILD_RC%"=="0" goto BUILD_RC_OK
set "BUILD_REASON=the build stopped with code %BUILD_RC%. See build-log.txt."
if "%BUILD_RC%"=="10" set "BUILD_REASON=PYTHON MISSING - Python was not found."
if "%BUILD_RC%"=="11" set "BUILD_REASON=sokhi.py was missing in this folder."
if "%BUILD_RC%"=="12" set "BUILD_REASON=sokhi_app.py was missing in this folder."
if "%BUILD_RC%"=="13" set "BUILD_REASON=TOOL INSTALL - build tools could not be installed. Check internet."
if "%BUILD_RC%"=="14" set "BUILD_REASON=BUILD - PyInstaller failed. See build-log.txt."
if "%BUILD_RC%"=="15" set "BUILD_REASON=EXE LOCKED - Sokhi.exe is still running. Close it or end it in Task Manager."
if "%BUILD_RC%"=="16" set "BUILD_REASON=BUILD OUTPUT - the new Sokhi.exe was missing or too small."
if "%BUILD_RC%"=="17" set "BUILD_REASON=_internal MISSING - the new build had no usable _internal folder."
if "%BUILD_RC%"=="18" set "BUILD_REASON=COPY - new files could not be copied. Sokhi may be running or the disk may be full."
if "%BUILD_RC%"=="19" set "BUILD_REASON=VERIFY - Sokhi.exe was missing, too small, or still the old file."
if "%BUILD_RC%"=="20" set "BUILD_REASON=_internal MISSING - _internal was missing or empty after copying."
if "%BUILD_RC%"=="21" set "BUILD_REASON=VERIFY - the safety checks could not run."
set "FAIL_CODE=14"
set "FAIL_TEXT=BUILD - %BUILD_REASON%"
goto FINAL_FAIL
:BUILD_RC_OK
if exist "Sokhi.exe" goto EXE_EXISTS
set "FAIL_CODE=15"
set "FAIL_TEXT=VERIFY - Sokhi.exe is missing after the build."
goto FINAL_FAIL
:EXE_EXISTS
if exist "_internal" goto INTERNAL_EXISTS
set "FAIL_CODE=15"
set "FAIL_TEXT=_internal MISSING - the _internal folder is missing after the build, so Sokhi.exe cannot run."
goto FINAL_FAIL
:INTERNAL_EXISTS
powershell -NoProfile -Command "$exe=Get-Item 'Sokhi.exe'; $start=[int64]$env:BUILD_START_TICKS; if ($exe.Length -lt 10000 -or $exe.LastWriteTime.Ticks -lt ($start - 20000000)) { exit 19 }; if (-not (Get-ChildItem '_internal' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1)) { exit 20 }; exit 0"
set "VERIFY_RC=%ERRORLEVEL%"
if "%VERIFY_RC%"=="0" goto VERIFIED
set "FAIL_CODE=15"
set "FAIL_TEXT=VERIFY - Sokhi.exe is not a fresh new file, or _internal is empty."
if "%VERIFY_RC%"=="19" set "FAIL_TEXT=VERIFY - Sokhi.exe is too small or still the old file (its timestamp did not change during the build)."
if "%VERIFY_RC%"=="20" set "FAIL_TEXT=_internal MISSING - the _internal folder is empty after the build."
goto FINAL_FAIL
:VERIFIED
echo.
echo ================================================
echo   SUCCESS: Sokhi updated to v%NEWVER% and Sokhi.exe
echo   was rebuilt and verified.
echo   Verified: fresh Sokhi.exe timestamp, and the
echo   _internal folder is present next to it.
echo   Your data folder, PIN and key were not touched.
echo   Old code is backed up in backups\code
echo ================================================
echo.
echo Now open Sokhi from the Desktop icon.
echo First open may be slow while Windows Defender scans - give it a minute.
call :PRINT_SAFE_MODE
pause
endlocal & exit /b 0
:BUILD_PENDING
echo.
echo ================================================
echo   PARTIAL SUCCESS: Code updated to v%NEWVER%, but
echo   Sokhi.exe was NOT rebuilt yet.
echo   The old Sokhi.exe may still freeze. To finish,
echo   double-click build-sokhi-exe.bat in this folder
echo   and wait for its SUCCESS line.
echo   Old code is backed up in backups\code
echo ================================================
call :PRINT_SAFE_MODE
pause
endlocal & exit /b 2
:BACKUP_FAIL
set "FAIL_CODE=12"
set "FAIL_TEXT=BACKUP - your current files could not be backed up, so nothing was replaced. Check free disk space, then run this file again."
goto FINAL_FAIL
:REPLACE_FAIL
set "FAIL_CODE=13"
set "FAIL_TEXT=REPLACE - a code file could not be replaced. Sokhi may still be running, or a file is locked. Close Sokhi fully, then run this file again."
goto FINAL_FAIL
:VERIFY_TOOL_FAIL
set "FAIL_CODE=15"
set "FAIL_TEXT=VERIFY - Windows PowerShell could not run the safety checks, so the build was not started."
goto FINAL_FAIL
:FINAL_FAIL
del /q sokhi_new.py sokhi_app_new.py build-sokhi-exe-new.bat sokhi_update_version.txt sokhi_build_start.txt >nul 2>nul
if "%REPLACED%"=="1" call :ROLLBACK_CODE
echo.
echo ================================================
echo   FAILED: %FAIL_TEXT%
if "%REPLACED%"=="1" echo   Your old code files were restored from backup.
if "%REPLACED%"=="0" echo   Nothing was changed.
echo   Your data folder, PIN and key were not touched.
echo ================================================
echo.
echo Fix the reason above, then run this updater again.
echo Do not only run the build file after a FAILED update,
echo because the old code was restored on purpose.
call :PRINT_SAFE_MODE
pause
endlocal & exit /b %FAIL_CODE%
:ROLLBACK_CODE
echo.
echo Restoring your old code files from backup...
if "%HAD_SOKHI%"=="0" goto RB_SOKHI_ABSENT
copy /Y "%BAK_SOKHI%" "sokhi.py" >nul
if errorlevel 1 echo WARNING: Could not restore sokhi.py from %BAK_SOKHI%
goto RB_APP
:RB_SOKHI_ABSENT
if exist "sokhi.py" del /q "sokhi.py" >nul 2>nul
:RB_APP
if "%HAD_APP%"=="0" goto RB_APP_ABSENT
copy /Y "%BAK_APP%" "sokhi_app.py" >nul
if errorlevel 1 echo WARNING: Could not restore sokhi_app.py from %BAK_APP%
goto RB_BUILD
:RB_APP_ABSENT
if exist "sokhi_app.py" del /q "sokhi_app.py" >nul 2>nul
:RB_BUILD
if "%HAD_BUILD%"=="0" goto RB_BUILD_ABSENT
copy /Y "%BAK_BUILD%" "build-sokhi-exe.bat" >nul
if errorlevel 1 echo WARNING: Could not restore build-sokhi-exe.bat from %BAK_BUILD%
goto RB_DONE
:RB_BUILD_ABSENT
if exist "build-sokhi-exe.bat" del /q "build-sokhi-exe.bat" >nul 2>nul
:RB_DONE
echo Rollback finished. Backup copies stay in backups\code
exit /b 0
:PRINT_SAFE_MODE
echo.
echo SAFE MODE - if Sokhi opens but freezes or shows Not Responding:
echo   Easiest: double-click "Sokhi Safe Mode" on your Desktop.
echo   That shortcut is created by a successful build.
echo   Or, in this folder, run:  Sokhi.exe --safe-mode
echo.
exit /b 0
