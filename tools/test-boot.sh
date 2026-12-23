#!/bin/sh
# Boots an ISO in QEMU, with nobody watching, and saves a screenshot every
# few minutes, so you can see how far it got.
#
# Usage: tools/test-boot.sh <iso> <folder for screenshots> [minutes]
# Needs qemu-system-x86_64. Uses KVM (much faster) if this computer allows it.

set -eu
ISO=$1
SHOTS=$2
MINUTES=${3:-20}
mkdir -p "$SHOTS"

ACCEL=""
[ -w /dev/kvm ] && ACCEL="-enable-kvm -cpu host"

MONITOR="$SHOTS/monitor.sock"
rm -f "$MONITOR"
qemu-system-x86_64 $ACCEL -m 4096 -smp 4 -vga std -display none \
    -cdrom "$ISO" -boot d -nic user \
    -monitor unix:"$MONITOR",server,nowait &
QEMU=$!

i=0
while [ $i -lt "$MINUTES" ]; do
    sleep 60
    i=$((i + 1))
    printf 'screendump %s/minute-%02d.ppm\n' "$SHOTS" $i | \
        python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.sendall(sys.stdin.buffer.read()); import time; time.sleep(1)' "$MONITOR"
    echo "minute $i: screenshot saved"
done
kill $QEMU
