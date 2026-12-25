#!/bin/sh
# Gets a finished ISO ready for a GitHub release. GitHub takes files up to 2 GB, so the ISO is cut
# into parts, with a small file that joins them again.
#
#   tools/make-release.sh <iso> <update folder> <output folder>
set -eu
iso=$1; update=$2; out=$3
version=$(cat "$(dirname "$0")/../overlay/usr/share/vatayana/version")
name=vatayana-$version.iso
for about in "$update"/vatayana-update-*.json; do
    [ -s "$about.sig" ] || { echo "The update isn't signed: run tools/make-update.py sign $update" >&2; exit 1; }
done
mkdir -p "$out"
if [ -n "$(find "$out" -mindepth 1 -maxdepth 1 -print -quit)" ]; then
    echo "Choose an empty folder for the release." >&2
    exit 1
fi

split -b 1900M --numeric-suffixes=1 -a 1 "$iso" "$out/$name.part"
whole=$(sha256sum "$iso" | cut -d' ' -f1)
cp "$update"/vatayana-update* "$out/"
cd "$out"
parts=$(echo "$name".part*)

sed 's/$/\r/' > join-on-windows.bat <<EOF2
@echo off
cd /d "%~dp0" || exit /b 1
if exist "$name" (
    echo $name already exists. Move it before joining the parts again.
    pause
    exit /b 1
)
echo Joining the parts. This takes a few minutes.
copy /y /b $(echo "$parts" | sed 's/ / + /g') $name
if errorlevel 1 goto wrong
certutil -hashfile $name SHA256 | findstr /i $whole >nul
if errorlevel 1 goto wrong
echo Done. $name is ready to write to a USB stick, and you can delete the parts.
pause
exit /b 0
:wrong
del $name 2>nul
echo That didn't work. Check that all the parts are here and fully downloaded, and that the disk has 7 GB free.
pause
exit /b 1
EOF2

cat > join-on-linux-or-mac.sh <<EOF2
#!/bin/sh
# Run it with:  sh join-on-linux-or-mac.sh
set -e
cd "\$(dirname "\$0")"
if [ -e "$name" ] || [ -L "$name" ]; then
    echo "$name already exists. Move it before joining the parts again." >&2
    exit 1
fi
echo "Joining the parts. This takes a few minutes."
if cat $parts > $name && [ "\$( (sha256sum $name 2>/dev/null || shasum -a 256 $name) | cut -d' ' -f1)" = $whole ]; then
    echo "Done. $name is ready to write to a USB stick, and you can delete the parts."
else
    rm -f $name
    echo "A part is missing or damaged. Download it again."
    exit 1
fi
EOF2
{ echo "$whole  $name"; sha256sum "$name".part* vatayana-update*; } > SHA256SUMS
ls -lh
