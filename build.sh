#!/bin/sh
# Builds Vatayana: Kubuntu 26.04 with a familiar, Windows-like desktop.
#
#   1. Download the official Kubuntu ISO (and check it's the genuine one).
#   2. Unpack the system inside it.
#   3. Install all updates and extra software (customise.sh), and copy in
#      Vatayana's settings, wallpaper and icon (the overlay/ folder).
#   4. Check the result (tools/check-system.sh) and pack it back up.
#   5. Make a new ISO that boots and installs just like Kubuntu's.
#
# Run it with Docker (see README.md), or on Ubuntu/Debian as root with curl,
# python3, squashfs-tools, xorriso and initramfs-tools-core. Needs about 30 GB free.

set -eu

KUBUNTU_VERSION=26.04.1
KUBUNTU_ISO=kubuntu-$KUBUNTU_VERSION-desktop-amd64.iso
KUBUNTU_URL=https://cdimage.ubuntu.com/kubuntu/releases/26.04/release/$KUBUNTU_ISO
KUBUNTU_SHA256=831e4d4bb85098339ba43d3502cd6619b27e76daf37246a084cd68a6413090b8

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-$HERE/work}
OUT=${OUT:-$HERE/vatayana-26.04-amd64.iso}

say() { printf '\n== %s\n' "$*"; }

if [ "$(id -u)" != 0 ]; then
    echo "Please run this as root (the system's files must keep their owners)." >&2
    exit 1
fi
"$HERE/tools/make-update.py" check-public        # without it, nobody's computer would accept an update
case "$OUT" in /*) ;; *) OUT=$PWD/$OUT ;; esac
mkdir -p "$WORK"
cd -P "$WORK"
WORK=$PWD
exec 9<.
flock -n 9 || { echo "Another build is using this folder." >&2; exit 1; }
# Cleanup removes whole folders. Only reuse those made by our own builds.
for folder in root iso-files unpacked-initrd update; do
    if [ "$WORK" = / ] || [ -L "$folder" ] || { [ -e "$folder" ] && [ ! -d .vatayana-work ]; }; then
        echo "Choose a dedicated build folder for WORK." >&2
        exit 1
    fi
done
mkdir -p .vatayana-work

# Step 3 lends parts of this computer to the unpacked system. They must be
# taken back before "root" is ever deleted, even if something goes wrong.
give_back() {
    for place in var/cache/apt/archives proc dev/pts dev; do
        if mountpoint -q "$WORK/root/$place"; then umount "$WORK/root/$place"; fi
    done
}
delete_root() { give_back; rm -rf --one-file-system root; }
trap give_back EXIT
trap 'exit 1' HUP INT TERM          # Ctrl+C too

say "1. Getting the Kubuntu ISO"
genuine() { echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c --status 2>/dev/null; }
# Carries on from a part-finished download, and gives up on a connection that has stalled for a minute.
download() { curl -fL --retry 5 --speed-limit 1000 --speed-time 60 -C - -o "$KUBUNTU_ISO" "$KUBUNTU_URL"; }
if ! genuine; then
    for wait in 5 15 30 60 60; do
        if download; then break; fi
        sleep "$wait"
    done
    genuine || { rm -f "$KUBUNTU_ISO"; download; }      # carrying on didn't work, so start again
fi
echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c

say "2. Unpacking the system"
delete_root; rm -rf iso-files
if [ "$(df -Pk . | awk 'NR == 2 { print $4 }')" -lt 19000000 ]; then       # better now than after an hour
    echo "Not enough space in $WORK: about 19 GB must be free for the rest." >&2
    exit 1
fi
mkdir iso-files
xorriso -osirrox on -indev "$KUBUNTU_ISO" \
    -extract /casper/filesystem.squashfs iso-files/filesystem.squashfs \
    -extract /boot/grub/grub.cfg iso-files/grub.cfg \
    -extract /boot/grub/loopback.cfg iso-files/loopback.cfg \
    -extract /md5sum.txt iso-files/md5sum.txt
chmod u+w iso-files/*
unsquashfs -q -n -d root iso-files/filesystem.squashfs
rm iso-files/filesystem.squashfs

say "3. Updating the system and adding Vatayana"
# Our lock screen goes where KDE keeps its own. This moves KDE's aside, and keeps KDE's updates from
# putting it back.
lock=/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreen.qml
chroot root dpkg-divert --quiet --local --rename --divert "${lock%.qml}.kde.qml" --add "$lock"
# The same for ntfsresize: ours looks first whether Windows is really shut down.
chroot root dpkg-divert --quiet --local --rename --divert /usr/sbin/ntfsresize.real --add /usr/sbin/ntfsresize
ln -s ../libexec/vatayana/ntfsresize root/usr/sbin/ntfsresize
# Copy the overlay in, always owned by the administrator and never writable by
# others, whoever owns the files here. Existing folders, and shortcuts to
# folders, are left as they are.
tar -C "$HERE/overlay" --owner=0 --group=0 --numeric-owner --mode='u+rwX,go+rX,go-w' -cf - . |
    tar -C root --no-overwrite-dir --keep-directory-symlink -xpf -
chmod 755 root/usr/bin/vatayana-* root/usr/libexec/vatayana/* root/usr/libexec/vatayana/winapps/*
"$HERE/tools/translate.py" check
"$HERE/tools/translate.py" install root

mkdir -p debs/partial
mount --bind /dev root/dev
mount --bind /dev/pts root/dev/pts
mount -t proc proc root/proc
mount --bind debs root/var/cache/apt/archives     # keep downloads for next time
mv root/etc/resolv.conf resolv.conf.original
cp /etc/resolv.conf root/etc/resolv.conf
cp "$HERE/customise.sh" "$HERE/tools/ready-rules.py" root/tmp/
env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root ${http_proxy:+http_proxy="$http_proxy"} \
    chroot root /bin/sh /tmp/customise.sh
chroot root python3 -I - < "$HERE/tools/check-keyboard.py"
rm -f root/tmp/customise.sh root/tmp/ready-rules.py root/etc/resolv.conf
mv resolv.conf.original root/etc/resolv.conf
give_back


# Desktop icons that start programs must be marked as allowed to run.
chmod 755 root/etc/skel/Desktop/home.desktop

# Kubuntu picks its look in its own defaults file. Point it at Vatayana's
# (the settings in /etc/xdg win anyway; this keeps both saying the same thing).
sed -i 's/^LookAndFeelPackage=.*/LookAndFeelPackage=org.vatayana.desktop/' \
    root/usr/share/kubuntu-default-settings/kf5-settings/kdeglobals

# The installer: Vatayana's name and pictures, and straight to the desktop when trying it.
sed -i 's/^branding: .*/branding: vatayana/' root/etc/calamares/settings.conf
sed -i 's/"kubuntu_boot"/"vatayana_boot"/; s/"kubuntu_2604"/"vatayana"/' root/etc/calamares/modules/partition.conf
# An encrypted system can only start from a separate /boot that isn't. The installer makes that by itself, but not for
# someone who divides the disk by hand: this makes it say so. tools/translate.py has the words.
cat >> root/etc/calamares/modules/partition.conf <<'EOF'
directoryFilesystemRestrictions:
    - directory: "/boot"
      allowedFilesystemTypes: ["ext4", "ext3", "ext2", "btrfs", "xfs"]
EOF
# Before the start-up files are made: an encrypted SSD hears which parts are empty. A mistake there doesn't stop the installer.
echo '    - "-/usr/libexec/vatayana/trim-encrypted"' >> root/etc/calamares/modules/shellprocess_fixconkeys_part2.conf
sed -i '/^showDonateUrl/d; s/requiredStorage:.*/requiredStorage:    25/; s/requiredRam:.*/requiredRam:        2/' \
    root/etc/calamares/modules/welcome.conf
# The languages in the image are ready to use. The installer only needs to make the chosen one if it's missing, not all 53 again.
sed -i "s/target_env_call(\['locale-gen'\])/target_env_call(['locale-gen', '--keep-existing'])/" \
    root/usr/lib/x86_64-linux-gnu/calamares/modules/localecfg/main.py
# No "Debug" button, and only one installer at a time however often it's clicked. First it says what could go wrong
# with Windows. Only a "Not now" there (3) keeps the installer from opening, never a mistake in our check.
# Without a graphics chip, the installer would draw its window non-stop, and copy far slower. See sddm.conf.d/zz-vatayana.conf.
sed -i 's#^calamares -D8;*$#if pgrep -x "calamares|before-install" > /dev/null; then exit; fi\n/usr/libexec/vatayana/before-install || [ $? != 3 ] || exit 0\nQT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000 QT_QUICK_BACKEND=software QV4_GC_TIMELIMIT=10000 calamares#' root/usr/bin/calamares-launch-normal
grep -q '^/usr/libexec/vatayana/before-install' root/usr/bin/calamares-launch-normal
# An external drive gets all of its own start-up files. And the installer must not put its own over Ubuntu's in
# EFI/BOOT: with Secure Boot, computers refuse those.
sed -i 's|^grubInstall:.*|grubInstall: "/usr/libexec/vatayana/start-up-files"|' root/etc/calamares/modules/bootloader.conf
echo 'installEFIFallback: false' >> root/etc/calamares/modules/bootloader.conf
sed -i '/^\(Name\|GenericName\|Comment\)/s/Kubuntu 26.04/Vatayana/; s/Kubuntu/Vatayana/g; s/^Icon=.*/Icon=system-software-install/' \
    root/usr/share/applications/kubuntu-calamares.desktop
sed -i 's|^Exec=.*|Exec=/usr/libexec/vatayana/start-live|' root/usr/share/wayland-sessions/kubuntu-live-environment.desktop

# KDE's programs look for the colours themselves here, not only for the name of the colour scheme.
sed -n '/^\[Color/,$p' root/usr/share/color-schemes/VatayanaLight.colors |
    awk '/^\[/ { keep = !/^\[(General|KDE)\]/; if (keep) print "" } keep && NF' >> root/etc/xdg/kdeglobals

# Firefox's picture lives inside Firefox, which isn't unpacked yet when the desktop first appears.
# Use our icon set's, so the taskbar never shows a question mark.
mkdir -p root/usr/local/share/applications
sed 's|^Icon=.*|Icon=firefox|' root/var/lib/snapd/desktop/applications/firefox_firefox.desktop \
    > root/usr/local/share/applications/firefox_firefox.desktop

# Name it in "About this System" (System Settings), keeping Kubuntu's credit.
version=$(cat root/usr/share/vatayana/version)
cat > root/etc/xdg/kcm-about-distrorc <<ABOUT
[General]
LogoPath=/usr/share/icons/hicolor/scalable/apps/vatayana-start.svg
Name=Vatayana
Version=$version (based on Kubuntu 26.04 LTS)
Website=https://github.com/Monoid13/VatayanaOS
ABOUT

say "4. Checking the system and packing it back up"
"$HERE/tools/make-update.py" list root
"$HERE/tools/check-system.sh" root
rm -rf "$WORK/update"
"$HERE/tools/make-update.py" pack root "$WORK/update"     # for computers that already have Vatayana

# The ISO starts from its own copy of the kernel, so give it the updated one.
kernel=$(cat root/tmp/kernel-version); rm root/tmp/kernel-version
cp "root/boot/vmlinuz-$kernel" iso-files/vmlinuz
cp "root/boot/initrd.img-$kernel" iso-files/initrd
rm -rf unpacked-initrd && unmkinitramfs iso-files/initrd unpacked-initrd
find unpacked-initrd -path '*conf/uuid.conf' -exec cat {} + > iso-files/casper-uuid
rm -rf unpacked-initrd
[ -s iso-files/casper-uuid ] || { echo "The start-up files have no ID." >&2; exit 1; }

# The lists of libraries and devices are already made. Without these marks, the first start would make them again.
sleep 1; touch root/etc/.updated root/var/.updated

rm -f filesystem.squashfs
mksquashfs root filesystem.squashfs -comp zstd -Xcompression-level 12 -b 262144 -noappend -quiet -no-progress
[ -n "${KEEP:-}" ] || delete_root        # makes room for the ISO

# The boot menu says Vatayana, over the golden sea. If a computer can't show
# pictures there, it falls back to the plain menu.
sed -i 's/Try or Install Kubuntu/Try or Install Vatayana/; s/"Kubuntu (safe graphics)"/"Vatayana (safe graphics)"/' \
    iso-files/grub.cfg iso-files/loopback.cfg
sed -i 's/^loadfont unicode$/if loadfont unicode; then\n\tset gfxmode=auto\n\tinsmod all_video\n\tinsmod gfxterm\n\tinsmod gfxmenu\n\tinsmod png\n\tinsmod jpeg\n\tterminal_output gfxterm\n\tloadfont \/boot\/grub\/vatayana\/inter.pf2\n\tset theme=\/boot\/grub\/vatayana\/theme.txt\n\texport theme\nfi/' iso-files/grub.cfg
sed -i '/^grub_platform$/d' iso-files/grub.cfg       # a stray line that only causes an error message
grep -q '^\sset theme=' iso-files/grub.cfg || { echo "The boot menu couldn't be changed." >&2; exit 1; }

# The ISO lists a checksum for every file, used by "check disc for defects".
md5_of() { md5sum "$1" | cut -d' ' -f1; }
awk -v sq="$(md5_of filesystem.squashfs)" -v grub="$(md5_of iso-files/grub.cfg)" \
    -v loop="$(md5_of iso-files/loopback.cfg)" \
    -v kernel="$(md5_of iso-files/vmlinuz)" -v initrd="$(md5_of iso-files/initrd)" \
    -v uuid="$(md5_of iso-files/casper-uuid)" '
    $2 == "./casper/filesystem.squashfs" { $1 = sq }
    $2 == "./boot/grub/grub.cfg"         { $1 = grub }
    $2 == "./boot/grub/loopback.cfg"     { $1 = loop }
    $2 == "./casper/vmlinuz"             { $1 = kernel }
    $2 == "./casper/initrd"              { $1 = initrd }
    $2 == "./.disk/casper-uuid-generic"  { $1 = uuid }
    { print }
' iso-files/md5sum.txt > iso-files/md5sum.new && mv iso-files/md5sum.new iso-files/md5sum.txt

say "5. Making the new ISO"
rm -f "$OUT"
# "replay" copies Kubuntu's boot setup (BIOS and UEFI) exactly.
xorriso -indev "$KUBUNTU_ISO" -outdev "$OUT" \
    -volid "Vatayana 26.04 amd64" \
    -map filesystem.squashfs /casper/filesystem.squashfs \
    -map iso-files/vmlinuz /casper/vmlinuz \
    -map iso-files/initrd /casper/initrd \
    -map iso-files/casper-uuid /.disk/casper-uuid-generic \
    -map iso-files/grub.cfg /boot/grub/grub.cfg \
    -map "$HERE/overlay/usr/share/grub/themes/vatayana" /boot/grub/vatayana \
    -map iso-files/loopback.cfg /boot/grub/loopback.cfg \
    -map iso-files/md5sum.txt /md5sum.txt \
    -boot_image any replay

[ -n "${KEEP:-}" ] || rm -f filesystem.squashfs
say "Done: $OUT"
ls -lh "$OUT"
