@echo off
rem Runs inside Windows by itself, once Windows is installed. It lets Linux show
rem single app windows, installs Office from Microsoft, and reports back.
title Vatayana: installing Office. Please leave this window open.
echo windows> \\host.lan\Data\status

rem WinApps' own settings for Windows
call "%~dp0winapps.bat"

set tries=0
:download
set /a tries+=1
curl.exe -fL -o "%~dp0setup.exe" https://officecdn.microsoft.com/pr/wsus/setup.exe
if not errorlevel 1 goto check
if %tries% geq 10 goto failed
timeout /t 30 /nobreak >nul
goto download

:check
rem Only run it if Microsoft really signed it.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = Get-AuthenticodeSignature '%~dp0setup.exe'; if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') { exit 1 }"
if errorlevel 1 goto failed

"%~dp0setup.exe" /configure "%~dp0office.xml"
if not exist "%ProgramFiles%\Microsoft Office\root\Office16\WINWORD.EXE" goto failed
echo done> \\host.lan\Data\status
exit /b 0

:failed
echo failed> \\host.lan\Data\status
exit /b 1
