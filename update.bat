@echo off
rem ===================================================================
rem  MathOS - update to a newer version
rem    * double-click: takes the newest mathos-v*.zip from Downloads
rem    * or drag a mathos-v*.zip onto this file
rem  Replaces the program files, rebuilds MathOS.exe and keeps the same
rem  Desktop icon. Your progress (%%APPDATA%%\MathOS) is never touched.
rem ===================================================================
setlocal EnableExtensions

rem --- run from a temporary copy, because this very file gets replaced ---
if not "%MATHOS_UPDATER%"=="1" (
    set "MATHOS_UPDATER=1"
    set "MATHOS_DIR=%~dp0"
    copy /y "%~f0" "%TEMP%\mathos_update.bat" >nul
    call "%TEMP%\mathos_update.bat" %*
    exit /b
)
set "TARGET=%MATHOS_DIR:~0,-1%"

set "ZIP=%~1"
if "%ZIP%"=="" (
    for /f "delims=" %%F in ('dir /b /o-d "%USERPROFILE%\Downloads\mathos-v*.zip" 2^>nul') do (
        set "ZIP=%USERPROFILE%\Downloads\%%F"
        goto :havezip
    )
    echo No mathos-v*.zip found in Downloads.
    echo Download the new version first, or drag the zip onto update.bat.
    goto :fail
)
:havezip
if not exist "%ZIP%" (
    echo File not found: %ZIP%
    goto :fail
)
echo Updating MathOS in "%TARGET%"
echo from "%ZIP%"
echo.

tasklist /FI "IMAGENAME eq MathOS.exe" 2>nul | find /I "MathOS.exe" >nul
if not errorlevel 1 (
    echo MathOS is running. Close the MathOS window, then press any key...
    pause >nul
)

set "STAGE=%TEMP%\mathos_new"
if exist "%STAGE%" rmdir /s /q "%STAGE%"
echo [1/3] Unpacking...
powershell -NoProfile -Command "Expand-Archive -LiteralPath '%ZIP%' -DestinationPath '%STAGE%' -Force" || goto :fail
if not exist "%STAGE%\mathos\mathos\__init__.py" (
    echo This zip does not look like a MathOS release.
    goto :fail
)

echo [2/3] Replacing program files (your progress is not touched)...
robocopy "%STAGE%\mathos" "%TARGET%" /E /NFL /NDL /NJH /NJS /NP /XD .venv dist _work >nul
if errorlevel 8 goto :fail
rmdir /s /q "%STAGE%"

echo [3/3] Building the new version...
call "%TARGET%\build_windows.bat" nopause || goto :fail

echo.
echo Update complete. Start MathOS from the Desktop icon.
pause
exit /b 0

:fail
echo.
echo UPDATE FAILED - see the messages above. Your progress is safe.
pause
exit /b 1
