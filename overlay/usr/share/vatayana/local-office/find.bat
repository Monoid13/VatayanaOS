@echo off
title Vatayana: looking for programs
cd /d %TEMP%
copy /y \\tsclient\vatayana\find.ps1 vatayana-find.ps1 >nul
powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File vatayana-find.ps1
del vatayana-find.ps1
