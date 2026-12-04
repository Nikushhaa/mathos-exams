@echo off
rem ===================================================================
rem  MathOS — Windows build
rem  1. creates .venv and installs dependencies
rem  2. validates content and runs tests (build stops on failure)
rem  3. builds dist\MathOS\MathOS.exe with PyInstaller
rem  4. builds dist\MathOS-Setup-x.y.z.exe if Inno Setup 6 is installed,
rem     otherwise puts a MathOS shortcut on the Desktop
rem ===================================================================
setlocal
cd /d "%~dp0"

where py >nul 2>nul && (set PY=py -3) || (set PY=python)

if not exist .venv (
    echo [1/4] Creating virtual environment...
    %PY% -m venv .venv || goto :fail
)
call .venv\Scripts\activate.bat || goto :fail

echo [1/4] Installing dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt -r requirements-dev.txt || goto :fail

echo [2/4] Validating content and running tests...
python -m mathos --validate || goto :fail
python -m pytest -q --ignore=tests/test_ui_smoke.py || goto :fail

echo [3/4] Building MathOS.exe...
pyinstaller build\mathos.spec --noconfirm --clean --distpath dist --workpath build\_work || goto :fail

echo [4/4] Packaging...
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
    %ISCC% build\installer.iss || goto :fail
    echo.
    echo Installer ready: dist\MathOS-Setup-*.exe
) else (
    echo Inno Setup not found - creating a Desktop shortcut to dist\MathOS\MathOS.exe instead.
    powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\MathOS.lnk');$s.TargetPath='%CD%\dist\MathOS\MathOS.exe';$s.WorkingDirectory='%CD%\dist\MathOS';$s.IconLocation='%CD%\dist\MathOS\MathOS.exe';$s.Save()"
)
echo.
echo Done.
if /i not "%~1"=="nopause" pause
exit /b 0

:fail
echo.
echo BUILD FAILED - see messages above.
if /i not "%~1"=="nopause" pause
exit /b 1
