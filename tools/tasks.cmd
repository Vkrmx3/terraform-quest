@echo off
setlocal EnableExtensions DisableDelayedExpansion
for %%D in ("%~dp0..") do set "QUEST_ROOT=%%~fD"
set "PY=%QUEST_ROOT%\.tools\python\python.exe"
if exist "%PY%" goto run
if /i "%~1"=="setup" goto bootstrap
if /i not "%~1"=="web-setup" goto missing
:bootstrap
set "ARCHIVE=cpython-3.12.12+20251120-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
set "CACHE=%QUEST_ROOT%\.tools\downloads"
set "QUEST_ARCHIVE=%CACHE%\%ARCHIVE%"
if not exist "%CACHE%\" mkdir "%CACHE%" || exit /b 1
if /i "%~2"=="--offline" goto offline
if not "%~2"=="" goto usage
if exist "%QUEST_ARCHIVE%" goto verify
"%SystemRoot%\System32\curl.exe" --fail --location --silent --show-error --max-time 180 "https://releases.astral.sh/github/python-build-standalone/releases/download/20251120/%ARCHIVE%" --output "%QUEST_ARCHIVE%.part" || exit /b 1
move /y "%QUEST_ARCHIVE%.part" "%QUEST_ARCHIVE%" >nul || exit /b 1
goto verify
:offline
if "%~3"=="" goto usage
if not exist "%~3\%ARCHIVE%" (
    echo Missing portable Python archive in the offline bundle. 1>&2
    exit /b 1
)
if /i not "%~f3\%ARCHIVE%"=="%QUEST_ARCHIVE%" copy /y "%~3\%ARCHIVE%" "%QUEST_ARCHIVE%" >nul || exit /b 1
:verify
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $s=[IO.File]::OpenRead($env:QUEST_ARCHIVE); try { $h=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($s)).Replace('-',''); if ($h -ne '70ecfaf0bfc58298db11d6389be92c29ec4ef8cd93ebb6a7e54b41d9fc056b10') { throw 'Portable CPython checksum mismatch' } } finally { $s.Dispose() }" || exit /b 1
set "STAGE=%QUEST_ROOT%\.tools\bootstrap-%RANDOM%-%RANDOM%"
mkdir "%STAGE%" || exit /b 1
"%SystemRoot%\System32\tar.exe" -xzf "%QUEST_ARCHIVE%" -C "%STAGE%" || exit /b 1
move "%STAGE%\python" "%QUEST_ROOT%\.tools\python" >nul || exit /b 1
rmdir "%STAGE%"
:run
"%PY%" -I -B "%~dp0tasks.py" %*
exit /b %errorlevel%
:missing
echo Run tools\tasks.cmd setup or web-setup first. 1>&2
exit /b 2
:usage
echo Usage: tools\tasks.cmd %~1 [--offline "bundle folder"] 1>&2
exit /b 2
