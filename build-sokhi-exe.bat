@echo off
setlocal EnableExtensions
title Sokhi App Build v2.13.0 (safe build)
set "EXITCODE=0"
set "NOPAUSE=0"
if /I "%~1"=="--no-pause" set "NOPAUSE=1"
cd /d "%~dp0"
echo ================================================
echo   Sokhi App v2.13.0 - safe rebuild of Sokhi.exe
echo   First time may take a few minutes. Please wait.
echo ================================================
echo.
echo IMPORTANT: Close Sokhi fully before this build.
echo If Sokhi is frozen or Not Responding, end Sokhi.exe
echo in Task Manager first. This build will stop safely
echo if Sokhi.exe is still running - nothing is changed.
echo.
set "PYCMD="
where python >nul 2>nul
if not errorlevel 1 set "PYCMD=python"
if defined PYCMD goto PY_OK
where py >nul 2>nul
if not errorlevel 1 set "PYCMD=py -3"
if not defined PYCMD goto NO_PYTHON
:PY_OK
if not exist "sokhi.py" goto NO_SOKHI
if not exist "sokhi_app.py" goto NO_LAUNCHER
tasklist /FI "IMAGENAME eq Sokhi.exe" 2>nul | find /I "Sokhi.exe" >nul
if not errorlevel 1 goto EXE_RUNNING
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%i"
if not defined STAMP set "STAMP=%RANDOM%-%RANDOM%"
powershell -NoProfile -Command "[DateTime]::Now.Ticks | Set-Content -Path 'build_start_ticks.txt' -Encoding ASCII"
if errorlevel 1 goto VERIFY_TOOL_FAIL
set /p BUILD_START_TICKS=<build_start_ticks.txt
del /q build_start_ticks.txt >nul 2>nul
if not defined BUILD_START_TICKS goto VERIFY_TOOL_FAIL
echo.
echo Step 1 of 4: Installing or updating free tools
echo (PyInstaller, pywebview, pystray, pillow, segno, edge-tts)...
%PYCMD% -m pip install --upgrade --disable-pip-version-check pyinstaller pywebview pystray pillow segno edge-tts > build-log.txt 2>&1
if not errorlevel 1 goto TOOLS_OK
%PYCMD% -c "import PyInstaller, webview, pystray, PIL, segno, edge_tts" >nul 2>nul
if errorlevel 1 goto PIP_FAIL
echo WARNING: Tool update failed, but the tools are already
echo installed, so the build will continue with them.
echo Details are in build-log.txt.
:TOOLS_OK
echo.
echo Step 2 of 4: Building a fresh Sokhi.exe in dist folder...
echo (Your current Sokhi.exe is not touched yet.)
set "ICONARG="
if exist "sokhi.ico" set "ICONARG=--icon sokhi.ico"
%PYCMD% -m PyInstaller --noconfirm --clean --onedir --windowed --name Sokhi %ICONARG% --collect-all webview --collect-all PIL --collect-all segno --collect-all edge_tts --collect-submodules html --collect-submodules http --collect-submodules urllib --collect-submodules xml --collect-submodules email --collect-submodules encodings --hidden-import html --hidden-import html.entities --hidden-import html.parser --hidden-import http.client --hidden-import http.server --hidden-import urllib.error --hidden-import urllib.parse --hidden-import urllib.request --hidden-import xml.etree.ElementTree --hidden-import email --hidden-import encodings --hidden-import base64 --hidden-import collections --hidden-import copy --hidden-import csv --hidden-import ctypes --hidden-import datetime --hidden-import gzip --hidden-import hashlib --hidden-import hmac --hidden-import importlib.util --hidden-import io --hidden-import ipaddress --hidden-import json --hidden-import math --hidden-import pathlib --hidden-import platform --hidden-import random --hidden-import re --hidden-import secrets --hidden-import shutil --hidden-import socket --hidden-import struct --hidden-import subprocess --hidden-import threading --hidden-import unicodedata --hidden-import wave --hidden-import webbrowser --hidden-import winreg --hidden-import zlib --hidden-import edge_tts --hidden-import edge_tts.__main__ --hidden-import segno --hidden-import pystray._win32 sokhi_app.py >> build-log.txt 2>&1
if errorlevel 1 goto BUILD_FAIL
if not exist "dist\Sokhi\Sokhi.exe" goto DIST_EXE_MISSING
if not exist "dist\Sokhi\_internal" goto DIST_INTERNAL_MISSING
powershell -NoProfile -Command "if ((Get-Item 'dist\Sokhi\Sokhi.exe').Length -lt 10000) { exit 16 }; if (-not (Get-ChildItem 'dist\Sokhi\_internal' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1)) { exit 17 }; exit 0"
set "DIST_RC=%ERRORLEVEL%"
if "%DIST_RC%"=="16" goto DIST_EXE_MISSING
if "%DIST_RC%"=="17" goto DIST_INTERNAL_MISSING
if not "%DIST_RC%"=="0" goto VERIFY_TOOL_FAIL
echo New build verified in dist folder: Sokhi.exe and _internal are present.
echo.
echo Step 3 of 4: Replacing the old Sokhi.exe safely...
echo (Old files are kept until the new ones pass verification.)
tasklist /FI "IMAGENAME eq Sokhi.exe" 2>nul | find /I "Sokhi.exe" >nul
if not errorlevel 1 goto EXE_RUNNING
set "EXE_BAK=Sokhi.exe.before-%STAMP%.bak"
set "INTERNAL_OLD=_internal_before_%STAMP%"
set "HAD_EXE=0"
set "HAD_INTERNAL=0"
if exist "Sokhi.exe" set "HAD_EXE=1"
if exist "_internal" set "HAD_INTERNAL=1"
if "%HAD_EXE%"=="0" goto SKIP_EXE_BAK
copy /Y "Sokhi.exe" "%EXE_BAK%" >nul
if errorlevel 1 goto BACKUP_FAIL
if not exist "%EXE_BAK%" goto BACKUP_FAIL
:SKIP_EXE_BAK
if "%HAD_INTERNAL%"=="0" goto SKIP_INTERNAL_RENAME
ren "_internal" "%INTERNAL_OLD%"
if exist "_internal" goto INTERNAL_LOCKED
if not exist "%INTERNAL_OLD%" goto INTERNAL_LOCKED
:SKIP_INTERNAL_RENAME
xcopy /e /i /y /q "dist\Sokhi" "." >nul
set "XCOPY_RC=%ERRORLEVEL%"
if not "%XCOPY_RC%"=="0" goto COPY_FAIL
if not exist "Sokhi.exe" goto LIVE_EXE_BAD
if not exist "_internal" goto LIVE_INTERNAL_BAD
powershell -NoProfile -Command "$exe=Get-Item 'Sokhi.exe'; $start=[int64]$env:BUILD_START_TICKS; if ($exe.Length -lt 10000 -or $exe.LastWriteTime.Ticks -lt ($start - 20000000)) { exit 19 }; if (-not (Get-ChildItem '_internal' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1)) { exit 20 }; exit 0"
set "LIVE_RC=%ERRORLEVEL%"
if "%LIVE_RC%"=="19" goto LIVE_EXE_BAD
if "%LIVE_RC%"=="20" goto LIVE_INTERNAL_BAD
if not "%LIVE_RC%"=="0" goto LIVE_VERIFY_FAIL
echo Verified: Sokhi.exe is new (fresh timestamp) and _internal is present.
if exist "%EXE_BAK%" del /q "%EXE_BAK%" >nul 2>nul
if exist "%INTERNAL_OLD%" rmdir /s /q "%INTERNAL_OLD%" >nul 2>nul
if exist "%INTERNAL_OLD%" echo WARNING: Old folder %INTERNAL_OLD% could not be deleted. You may delete it later.
rmdir /s /q build >nul 2>nul
rmdir /s /q dist >nul 2>nul
del /q Sokhi.spec >nul 2>nul
echo.
echo Step 4 of 4: Creating Desktop shortcuts...
set "SOKHI_DIR=%CD%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $ws=New-Object -ComObject WScript.Shell; $desk=[Environment]::GetFolderPath('Desktop'); $lnk=$ws.CreateShortcut([IO.Path]::Combine($desk,'Sokhi.lnk')); $lnk.TargetPath=[IO.Path]::Combine($env:SOKHI_DIR,'Sokhi.exe'); $lnk.WorkingDirectory=$env:SOKHI_DIR; if (Test-Path ([IO.Path]::Combine($env:SOKHI_DIR,'sokhi.ico'))) { $lnk.IconLocation=([IO.Path]::Combine($env:SOKHI_DIR,'sokhi.ico'))+',0' }; $lnk.Description='Sokhi'; $lnk.Save(); $safe=$ws.CreateShortcut([IO.Path]::Combine($desk,'Sokhi Safe Mode.lnk')); $safe.TargetPath=[IO.Path]::Combine($env:SOKHI_DIR,'Sokhi.exe'); $safe.Arguments='--safe-mode'; $safe.WorkingDirectory=$env:SOKHI_DIR; if (Test-Path ([IO.Path]::Combine($env:SOKHI_DIR,'sokhi.ico'))) { $safe.IconLocation=([IO.Path]::Combine($env:SOKHI_DIR,'sokhi.ico'))+',0' }; $safe.Description='Sokhi Safe Mode'; $safe.Save(); exit 0 } catch { exit 1 }"
if errorlevel 1 echo WARNING: Desktop shortcuts could not be created. Sokhi.exe itself is ready in this folder.
echo.
echo ================================================
echo   SUCCESS: Sokhi.exe rebuilt and verified.
echo   Sokhi.exe is new and the _internal folder is present.
echo.
echo   Now double-click the Sokhi icon on your Desktop.
echo   Keep the _internal folder next to Sokhi.exe - do not delete it.
echo   First open may be slow while Windows Defender scans
echo   the new exe - give it a minute.
echo   Your PIN is in this folder: data\pin.txt
echo ================================================
set "EXITCODE=0"
goto END
:NO_PYTHON
echo.
echo FAILED: PYTHON MISSING - Python was not found on this PC.
echo Nothing was changed. Install free Python:
echo https://www.python.org/downloads/
echo IMPORTANT: during install, tick 'Add python.exe to PATH'.
echo Then run this file again.
set "EXITCODE=10"
goto END
:NO_SOKHI
echo.
echo FAILED: sokhi.py is not in this folder.
echo Nothing was changed. Put this file in the real Sokhi folder
echo (the one that has sokhi.py and the data folder), then run again.
set "EXITCODE=11"
goto END
:NO_LAUNCHER
echo.
echo FAILED: sokhi_app.py is missing in this folder.
echo Nothing was changed. Run Sokhi-Update-One-Click.bat first,
echo or make sure all app files are in this folder.
set "EXITCODE=12"
goto END
:PIP_FAIL
echo.
echo FAILED: TOOL INSTALL - the build tools could not be installed
echo and are not already present. Nothing was changed.
echo Check your internet connection, then run this file again.
echo Details are saved in build-log.txt - send a photo of it to Sokhi.
set "EXITCODE=13"
goto END
:BUILD_FAIL
echo.
echo FAILED: BUILD - PyInstaller could not build Sokhi.exe.
echo Your old Sokhi.exe and _internal were not touched.
echo Details are saved in build-log.txt - send a photo of it to Sokhi.
set "EXITCODE=14"
goto END
:EXE_RUNNING
echo.
echo FAILED: EXE LOCKED - Sokhi.exe is still running.
echo Nothing was changed. Close Sokhi from the tray icon.
echo If it is frozen or Not Responding, open Task Manager,
echo end Sokhi.exe, then run this file again.
set "EXITCODE=15"
goto END
:DIST_EXE_MISSING
echo.
echo FAILED: BUILD OUTPUT - the new Sokhi.exe is missing or too small
echo in dist\Sokhi. Your old Sokhi.exe was not touched.
echo Details are saved in build-log.txt - send a photo of it to Sokhi.
set "EXITCODE=16"
goto END
:DIST_INTERNAL_MISSING
echo.
echo FAILED: _internal MISSING - the new build has no usable
echo _internal folder in dist\Sokhi. Your old files were not touched.
echo Details are saved in build-log.txt - send a photo of it to Sokhi.
set "EXITCODE=17"
goto END
:BACKUP_FAIL
echo.
echo FAILED: BACKUP - the old Sokhi.exe could not be backed up,
echo so the build stopped before replacing anything.
echo Close Sokhi fully, check free disk space, then run again.
if exist "%EXE_BAK%" del /q "%EXE_BAK%" >nul 2>nul
set "EXITCODE=18"
goto END
:INTERNAL_LOCKED
echo.
echo FAILED: EXE LOCKED - the old _internal folder could not be
echo moved aside, so nothing was replaced.
echo Close Sokhi fully. If it is frozen, end Sokhi.exe in
echo Task Manager, then run this file again.
if exist "%EXE_BAK%" del /q "%EXE_BAK%" >nul 2>nul
set "EXITCODE=15"
goto END
:COPY_FAIL
set "EXITCODE=18"
set "FAILREASON=COPY - the new files could not be copied into this folder. Sokhi may still be running, or the disk may be full."
goto ROLLBACK
:LIVE_EXE_BAD
set "EXITCODE=19"
set "FAILREASON=VERIFY - Sokhi.exe is missing, too small, or still the old file (timestamp did not change)."
goto ROLLBACK
:LIVE_INTERNAL_BAD
set "EXITCODE=20"
set "FAILREASON=_internal MISSING - the _internal folder is missing or empty after copying."
goto ROLLBACK
:LIVE_VERIFY_FAIL
set "EXITCODE=21"
set "FAILREASON=VERIFY - the new Sokhi.exe could not be verified after copying."
goto ROLLBACK
:ROLLBACK
echo.
echo Rolling back to your old Sokhi.exe and _internal folder...
if exist "Sokhi.exe" del /q "Sokhi.exe" >nul 2>nul
if "%HAD_EXE%"=="1" if exist "%EXE_BAK%" move /Y "%EXE_BAK%" "Sokhi.exe" >nul
if exist "_internal" rmdir /s /q "_internal" >nul 2>nul
if "%HAD_INTERNAL%"=="1" if exist "%INTERNAL_OLD%" ren "%INTERNAL_OLD%" "_internal"
if "%HAD_EXE%"=="1" if not exist "Sokhi.exe" echo WARNING: Rollback could not restore Sokhi.exe. Backup file: %EXE_BAK%
if "%HAD_INTERNAL%"=="1" if not exist "_internal" echo WARNING: Rollback could not restore _internal. Old folder: %INTERNAL_OLD%
echo.
echo FAILED: %FAILREASON%
echo Your old files were restored from backup where possible.
echo Close Sokhi fully, then run this file again.
echo Details are saved in build-log.txt - send a photo of it to Sokhi.
goto END
:VERIFY_TOOL_FAIL
echo.
echo FAILED: VERIFY - Windows PowerShell could not run the
echo safety checks, so the build stopped. Nothing was replaced.
echo Restart the PC and run this file again.
set "EXITCODE=21"
goto END
:END
echo.
echo SAFE MODE - if Sokhi opens but freezes or shows Not Responding:
echo   Easiest: double-click "Sokhi Safe Mode" on your Desktop.
echo   That shortcut is created by a successful build.
echo   Or, in this folder, run:  Sokhi.exe --safe-mode
echo.
if "%NOPAUSE%"=="1" goto END_NOPAUSE
pause
:END_NOPAUSE
endlocal & exit /b %EXITCODE%
