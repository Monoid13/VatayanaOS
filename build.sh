#!/bin/sh
# Builds Fenestra: Kubuntu 24.04 with a familiar, Windows-like desktop.
#
#   1. Download the official Kubuntu ISO (and check it's the genuine one).
#   2. Unpack the system inside it.
#   3. Copy in Fenestra's settings, wallpaper and icon (the overlay/ folder).
#   4. Pack the system back up, and make a new ISO that boots and installs
#      just like Kubuntu's.
#
# Run it with Docker (see README.md), or on Ubuntu/Debian as root with
# curl, squashfs-tools and xorriso installed. Needs about 25 GB of free space.

set -eu

KUBUNTU_VERSION=24.04.5
KUBUNTU_ISO=kubuntu-$KUBUNTU_VERSION-desktop-amd64.iso
KUBUNTU_URL=https://cdimage.ubuntu.com/kubuntu/releases/24.04/release/$KUBUNTU_ISO
KUBUNTU_SHA256=ae59e59c54337bcd8f8e60825b4a3f58797121ae0e89855524ffc92b8075c1d6

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-$HERE/work}
OUT=${OUT:-$HERE/fenestra-24.04-amd64.iso}

say() { printf '\n== %s\n' "$*"; }

if [ "$(id -u)" != 0 ]; then
    echo "Please run this as root (the system's files must keep their owners)." >&2
    exit 1
fi
mkdir -p "$WORK"
cd "$WORK"

say "1. Getting the Kubuntu ISO"
if [ ! -f "$KUBUNTU_ISO" ] || ! echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c --quiet 2>/dev/null; then
    curl -fL --retry 5 -C - -o "$KUBUNTU_ISO" "$KUBUNTU_URL"
fi
echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c

say "2. Unpacking the system"
rm -rf root iso-files && mkdir iso-files
xorriso -osirrox on -indev "$KUBUNTU_ISO" \
    -extract /casper/filesystem.squashfs iso-files/filesystem.squashfs \
    -extract /boot/grub/grub.cfg iso-files/grub.cfg \
    -extract /boot/grub/loopback.cfg iso-files/loopback.cfg \
    -extract /casper/SHA256SUMS iso-files/SHA256SUMS \
    -extract /md5sum.txt iso-files/md5sum.txt
chmod u+w iso-files/*
unsquashfs -q -d root iso-files/filesystem.squashfs
rm iso-files/filesystem.squashfs

say "3. Adding Fenestra's settings"
cp -a "$HERE/overlay/." root/
chown -R root:root root/etc/xdg root/etc/skel root/usr/share/plasma/look-and-feel/org.fenestra.desktop \
    root/usr/share/wallpapers/Fenestra root/usr/share/icons/hicolor/scalable/apps/fenestra-start.svg \
    root/etc/fenestra-release

# KDE's welcome tour would pop up at the first login. Fenestra starts quietly.
rm -f root/etc/xdg/autostart/org.kde.plasma-welcome.desktop

# Desktop icons that start programs must be marked as allowed to run.
chmod 755 root/etc/skel/Desktop/home.desktop

# Kubuntu picks its look in its own defaults file. Point it at Fenestra's
# (the settings in /etc/xdg win anyway; this keeps both saying the same thing).
sed -i 's/^LookAndFeelPackage=.*/LookAndFeelPackage=org.fenestra.desktop/' \
    root/usr/share/kubuntu-default-settings/kf5-settings/kdeglobals

# Name it in "About this System" (System Settings), keeping Kubuntu's credit.
cat > root/etc/xdg/kcm-about-distrorc <<'ABOUT'
[General]
LogoPath=/usr/share/icons/hicolor/scalable/apps/fenestra-start.svg
Name=Fenestra
Version=24.04 (based on Kubuntu 24.04 LTS)
Website=https://kubuntu.org
ABOUT

say "4. Packing the system back up (this takes a while)"
rm -f filesystem.squashfs
mksquashfs root filesystem.squashfs -comp gzip -b 131072 -noappend -quiet
printf '%s' "$(du -sx --block-size=1 root | cut -f1)" > iso-files/filesystem.size

# The boot menu says Fenestra.
sed -i 's/Try or Install Kubuntu/Try or Install Fenestra/; s/"Kubuntu (safe graphics)"/"Fenestra (safe graphics)"/' \
    iso-files/grub.cfg iso-files/loopback.cfg

# The ISO lists a checksum for every file, used by "check disc for defects".
printf '%s *filesystem.squashfs\n' "$(sha256sum filesystem.squashfs | cut -d' ' -f1)" > iso-files/SHA256SUMS
md5_of() { md5sum "$1" | cut -d' ' -f1; }
awk -v sq="$(md5_of filesystem.squashfs)" -v grub="$(md5_of iso-files/grub.cfg)" \
    -v loop="$(md5_of iso-files/loopback.cfg)" -v size="$(md5_of iso-files/filesystem.size)" \
    -v sums="$(md5_of iso-files/SHA256SUMS)" '
    $2 == "./casper/filesystem.squashfs" { $1 = sq }
    $2 == "./boot/grub/grub.cfg"         { $1 = grub }
    $2 == "./boot/grub/loopback.cfg"     { $1 = loop }
    $2 == "./casper/filesystem.size"     { $1 = size }
    $2 == "./casper/SHA256SUMS"          { $1 = sums }
    $2 != "./casper/SHA256SUMS.gpg"      { print }
' iso-files/md5sum.txt > iso-files/md5sum.new && mv iso-files/md5sum.new iso-files/md5sum.txt

say "5. Making the new ISO"
rm -f "$OUT"
# "replay" copies Kubuntu's boot setup (BIOS and UEFI) exactly. The old
# signature file is removed: it vouched for Kubuntu's files, not ours.
xorriso -indev "$KUBUNTU_ISO" -outdev "$OUT" \
    -volid "Fenestra 24.04 amd64" \
    -map filesystem.squashfs /casper/filesystem.squashfs \
    -map iso-files/filesystem.size /casper/filesystem.size \
    -map iso-files/SHA256SUMS /casper/SHA256SUMS \
    -rm /casper/SHA256SUMS.gpg -- \
    -map iso-files/grub.cfg /boot/grub/grub.cfg \
    -map iso-files/loopback.cfg /boot/grub/loopback.cfg \
    -map iso-files/md5sum.txt /md5sum.txt \
    -boot_image any replay

rm -rf root filesystem.squashfs
say "Done: $OUT"
ls -lh "$OUT"
