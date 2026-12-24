#!/bin/sh
# Builds Vatayana: Kubuntu 24.04 with a familiar, Windows-like desktop.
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

KUBUNTU_VERSION=24.04.5
KUBUNTU_ISO=kubuntu-$KUBUNTU_VERSION-desktop-amd64.iso
KUBUNTU_URL=https://cdimage.ubuntu.com/kubuntu/releases/24.04/release/$KUBUNTU_ISO
KUBUNTU_SHA256=ae59e59c54337bcd8f8e60825b4a3f58797121ae0e89855524ffc92b8075c1d6

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-$HERE/work}
OUT=${OUT:-$HERE/vatayana-24.04-amd64.iso}

say() { printf '\n== %s\n' "$*"; }

if [ "$(id -u)" != 0 ]; then
    echo "Please run this as root (the system's files must keep their owners)." >&2
    exit 1
fi
mkdir -p "$WORK"
cd "$WORK"

# Step 3 lends parts of this computer to the unpacked system. They must be
# taken back before "root" is ever deleted, even if something goes wrong.
give_back() {
    for place in var/cache/apt/archives proc dev/pts dev; do
        if mountpoint -q "$WORK/root/$place"; then umount "$WORK/root/$place"; fi
    done
}
delete_root() { give_back; rm -rf --one-file-system root; }
trap give_back EXIT

say "1. Getting the Kubuntu ISO"
if [ ! -f "$KUBUNTU_ISO" ] || ! echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c --quiet 2>/dev/null; then
    # Carry on from a part-finished download. If that can't work, start again.
    curl -fL --retry 5 -C - -o "$KUBUNTU_ISO" "$KUBUNTU_URL" ||
        { rm -f "$KUBUNTU_ISO"; curl -fL --retry 5 -o "$KUBUNTU_ISO" "$KUBUNTU_URL"; }
fi
echo "$KUBUNTU_SHA256  $KUBUNTU_ISO" | sha256sum -c

say "2. Unpacking the system"
delete_root; rm -rf iso-files; mkdir iso-files
xorriso -osirrox on -indev "$KUBUNTU_ISO" \
    -extract /casper/filesystem.squashfs iso-files/filesystem.squashfs \
    -extract /boot/grub/grub.cfg iso-files/grub.cfg \
    -extract /boot/grub/loopback.cfg iso-files/loopback.cfg \
    -extract /casper/SHA256SUMS iso-files/SHA256SUMS \
    -extract /md5sum.txt iso-files/md5sum.txt
chmod u+w iso-files/*
unsquashfs -q -d root iso-files/filesystem.squashfs
rm iso-files/filesystem.squashfs

say "3. Updating the system and adding Vatayana"
# Copy the overlay in, always owned by the administrator and never writable by
# others, whoever owns the files here. Existing folders, and shortcuts to
# folders, are left as they are.
tar -C "$HERE/overlay" --owner=0 --group=0 --numeric-owner --mode='u+rwX,go+rX,go-w' -cf - . |
    tar -C root --no-overwrite-dir --keep-directory-symlink -xpf -
chmod 755 root/usr/bin/vatayana-* root/usr/libexec/vatayana/*
# The three layouts share one lock screen.
for layout in classic dock; do
    cp -r root/usr/share/plasma/look-and-feel/org.vatayana.desktop/contents/lockscreen \
        "root/usr/share/plasma/look-and-feel/org.vatayana.$layout/contents/"
done
"$HERE/tools/translate.py" check
"$HERE/tools/translate.py" install root

mkdir -p debs/partial
mount --bind /dev root/dev
mount --bind /dev/pts root/dev/pts
mount -t proc proc root/proc
mount --bind debs root/var/cache/apt/archives     # keep downloads for next time
mv root/etc/resolv.conf resolv.conf.original
cp /etc/resolv.conf root/etc/resolv.conf
cp "$HERE/customise.sh" root/tmp/customise.sh
env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root ${http_proxy:+http_proxy="$http_proxy"} \
    chroot root /bin/sh /tmp/customise.sh
rm -f root/tmp/customise.sh root/etc/resolv.conf
mv resolv.conf.original root/etc/resolv.conf
give_back

# KDE's welcome tour would pop up at the first login. Vatayana starts quietly.
rm -f root/etc/xdg/autostart/org.kde.plasma-welcome.desktop

# Desktop icons that start programs must be marked as allowed to run.
chmod 755 root/etc/skel/Desktop/home.desktop

# Kubuntu picks its look in its own defaults file. Point it at Vatayana's
# (the settings in /etc/xdg win anyway; this keeps both saying the same thing).
sed -i 's/^LookAndFeelPackage=.*/LookAndFeelPackage=org.vatayana.desktop/' \
    root/usr/share/kubuntu-default-settings/kf5-settings/kdeglobals

# The installer: Vatayana's name and pictures, and straight to the desktop when trying it.
sed -i 's/^branding: .*/branding: vatayana/' root/etc/calamares/settings.conf
sed -i 's/"kubuntu_boot"/"vatayana_boot"/; s/"kubuntu_2404"/"vatayana"/' root/etc/calamares/modules/partition.conf
sed -i '/^\(Name\|GenericName\|Comment\)/s/Kubuntu 24.04 LTS/Vatayana/; s/Kubuntu/Vatayana/g; s/^Icon=.*/Icon=system-software-install/' \
    root/usr/share/applications/kubuntu-calamares.desktop
sed -i 's|^Exec=.*|Exec=/usr/libexec/vatayana/start-live|' root/usr/share/xsessions/kubuntu-live-environment.desktop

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
Version=$version (based on Kubuntu 24.04 LTS)
Website=https://github.com/Monoid13/VatayanaOS
ABOUT

say "4. Checking the system and packing it back up"
"$HERE/tools/make-update.py" list root
"$HERE/tools/check-system.sh" root
"$HERE/tools/make-update.py" pack root "$WORK/update"     # for computers that already have Vatayana

# The ISO starts from its own copy of the kernel, so give it the updated one.
kernel=$(cat root/tmp/kernel-version); rm root/tmp/kernel-version
cp "root/boot/vmlinuz-$kernel" iso-files/vmlinuz
cp "root/boot/initrd.img-$kernel" iso-files/initrd
rm -rf unpacked-initrd && unmkinitramfs iso-files/initrd unpacked-initrd
find unpacked-initrd -path '*conf/uuid.conf' -exec cat {} + > iso-files/casper-uuid
rm -rf unpacked-initrd
[ -s iso-files/casper-uuid ] || { echo "The start-up files have no ID." >&2; exit 1; }
chroot root dpkg-query -W -f '${binary:Package}\t${Version}\n' > iso-files/filesystem.manifest

rm -f filesystem.squashfs
mksquashfs root filesystem.squashfs -comp zstd -Xcompression-level 12 -b 262144 -noappend -quiet -no-progress
printf '%s' "$(du -sx --block-size=1 root | cut -f1)" > iso-files/filesystem.size

# The boot menu says Vatayana, over the golden sea. If a computer can't show
# pictures there, it falls back to the plain menu.
sed -i 's/Try or Install Kubuntu/Try or Install Vatayana/; s/"Kubuntu (safe graphics)"/"Vatayana (safe graphics)"/' \
    iso-files/grub.cfg iso-files/loopback.cfg
sed -i 's/^loadfont unicode$/if loadfont unicode; then\n\tset gfxmode=auto\n\tinsmod all_video\n\tinsmod gfxterm\n\tinsmod gfxmenu\n\tinsmod png\n\tinsmod jpeg\n\tterminal_output gfxterm\n\tloadfont \/boot\/grub\/vatayana\/inter.pf2\n\tset theme=\/boot\/grub\/vatayana\/theme.txt\n\texport theme\nfi/' iso-files/grub.cfg
sed -i '/^grub_platform$/d' iso-files/grub.cfg       # a stray line that only causes an error message
grep -q '^\sset theme=' iso-files/grub.cfg || { echo "The boot menu couldn't be changed." >&2; exit 1; }

# The ISO lists a checksum for every file, used by "check disc for defects".
printf '%s *filesystem.squashfs\n' "$(sha256sum filesystem.squashfs | cut -d' ' -f1)" > iso-files/SHA256SUMS
md5_of() { md5sum "$1" | cut -d' ' -f1; }
awk -v sq="$(md5_of filesystem.squashfs)" -v grub="$(md5_of iso-files/grub.cfg)" \
    -v loop="$(md5_of iso-files/loopback.cfg)" -v size="$(md5_of iso-files/filesystem.size)" \
    -v sums="$(md5_of iso-files/SHA256SUMS)" \
    -v kernel="$(md5_of iso-files/vmlinuz)" -v initrd="$(md5_of iso-files/initrd)" \
    -v uuid="$(md5_of iso-files/casper-uuid)" -v list="$(md5_of iso-files/filesystem.manifest)" '
    $2 == "./casper/filesystem.squashfs" { $1 = sq }
    $2 == "./boot/grub/grub.cfg"         { $1 = grub }
    $2 == "./boot/grub/loopback.cfg"     { $1 = loop }
    $2 == "./casper/filesystem.size"     { $1 = size }
    $2 == "./casper/SHA256SUMS"          { $1 = sums }
    $2 == "./casper/vmlinuz"             { $1 = kernel }
    $2 == "./casper/initrd"              { $1 = initrd }
    $2 == "./.disk/casper-uuid-generic"  { $1 = uuid }
    $2 == "./casper/filesystem.manifest" { $1 = list }
    $2 != "./casper/SHA256SUMS.gpg"      { print }
' iso-files/md5sum.txt > iso-files/md5sum.new && mv iso-files/md5sum.new iso-files/md5sum.txt

say "5. Making the new ISO"
rm -f "$OUT"
# "replay" copies Kubuntu's boot setup (BIOS and UEFI) exactly. The old
# signature file is removed: it vouched for Kubuntu's files, not ours.
xorriso -indev "$KUBUNTU_ISO" -outdev "$OUT" \
    -volid "Vatayana 24.04 amd64" \
    -map filesystem.squashfs /casper/filesystem.squashfs \
    -map iso-files/vmlinuz /casper/vmlinuz \
    -map iso-files/initrd /casper/initrd \
    -map iso-files/casper-uuid /.disk/casper-uuid-generic \
    -map iso-files/filesystem.manifest /casper/filesystem.manifest \
    -map iso-files/filesystem.size /casper/filesystem.size \
    -map iso-files/SHA256SUMS /casper/SHA256SUMS \
    -rm /casper/SHA256SUMS.gpg -- \
    -map iso-files/grub.cfg /boot/grub/grub.cfg \
    -map "$HERE/iso/boot/grub/vatayana" /boot/grub/vatayana \
    -map iso-files/loopback.cfg /boot/grub/loopback.cfg \
    -map iso-files/md5sum.txt /md5sum.txt \
    -boot_image any replay

[ -n "${KEEP:-}" ] || { delete_root; rm -f filesystem.squashfs; }
say "Done: $OUT"
ls -lh "$OUT"
