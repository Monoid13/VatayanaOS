@echo off
rem Builds Vatayana with Docker Desktop, starts it in a pretend computer and shows it in the browser.
rem The first time takes an hour or so. After that it starts straight away.
setlocal
title Vatayana
set "ISO=%USERPROFILE%\vatayana.iso"

docker info >nul 2>&1
if errorlevel 1 goto nodocker

docker ps --format "{{.Names}}" | findstr /x "vatayana" >nul
if not errorlevel 1 goto show
if exist "%ISO%" goto run

echo Building Vatayana. This downloads about 5 GB and can take an hour or more.
echo Keep this window open, and the computer awake.
echo.
docker rm -f vatayana-build >nul 2>&1
docker run --name vatayana-build --cap-add SYS_ADMIN --security-opt apparmor=unconfined ubuntu:24.04 sh -c "set -e; apt-get update; apt-get install -y ca-certificates curl openssh-client python3 squashfs-tools xorriso initramfs-tools-core zstd; cd /; (curl -fL https://github.com/Monoid13/VatayanaOS/archive/refs/heads/claude/dazzling-lamport-cw6sa3.tar.gz || curl -fL https://github.com/Monoid13/VatayanaOS/archive/refs/heads/main.tar.gz) > v.tar.gz; tar xzf v.tar.gz --no-same-permissions; cd VatayanaOS-*; OUT=/vatayana.iso ./build.sh"
if errorlevel 1 goto failed
docker cp vatayana-build:/vatayana.iso "%ISO%.part"
if errorlevel 1 goto failed
move /y "%ISO%.part" "%ISO%" >nul
if errorlevel 1 goto failed
docker rm vatayana-build >nul

:run
echo Starting the pretend computer.
docker run -d --rm --name vatayana -e RAM_SIZE=6G -e CPU_CORES=4 -e DISK_SIZE=40G -p 127.0.0.1:8006:8006 --device=/dev/kvm --device=/dev/net/tun --cap-add NET_ADMIN -v "%ISO%:/boot.iso" -v vatayana-disk:/storage --stop-timeout 120 docker.io/qemux/qemu
if errorlevel 1 goto failed
timeout /t 15 /nobreak >nul

:show
start "" http://localhost:8006
echo.
echo Vatayana is in your browser now, at http://localhost:8006
echo To switch it off, shut Vatayana down from its Start menu. You can close this window.
pause
exit /b 0

:nodocker
echo Docker Desktop isn't running. Start it, wait until it says it's running, then open this file again.
pause
exit /b 1

:failed
echo.
echo That didn't work. Take a picture of this window: the last lines say why.
pause
exit /b 1
