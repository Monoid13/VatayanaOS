#!/bin/sh
# Runs *inside* the unpacked system (build.sh starts it there). Installs every
# available update, adds Vatayana's extra software, and tightens security.
set -eu
export DEBIAN_FRONTEND=noninteractive LC_ALL=C

# Ubuntu's main server carries the security updates too, so one server is enough here.
cat > /tmp/build-sources.list <<'SOURCES'
deb http://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-security main restricted universe multiverse
SOURCES
apt() {
    apt-get -y -o Dir::Etc::SourceList=/tmp/build-sources.list -o Dir::Etc::SourceParts=/dev/null \
        -o Acquire::Retries=5 -o Acquire::http::Timeout=30 -o Dpkg::Use-Pty=0 -o Dpkg::Options::=--force-unsafe-io -o Dpkg::Options::=--force-confold "$@"
}

# Nothing should try to start while we're only preparing files.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 755 /usr/sbin/policy-rc.d

old_kernels=$(dpkg-query -W -f '${Package} ${db:Status-Status}\n' 'linux-image-[0-9]*' | awk '$2 == "installed" { print $1 }')

echo "-- Installing updates"
dpkg --add-architecture i386          # many Windows programs are 32-bit
apt update -qq
apt dist-upgrade -qq

echo "-- Adding software"
#   wine:         runs many Windows programs
#   flatpak:      thousands more apps in Discover, the app store
#   crosextra:    stand-ins for Calibri and Cambria, so Office documents keep their layout
#   kclock...:    a clock, screen recorder, camera, disk space viewer and colour picker
#   hplip...:     drivers for older printers;  hunspell...: British spelling
#   earlyoom:     closes the biggest app when memory runs out, before everything freezes
#   onboard:      a keyboard on the screen
#   tesseract-ocr, xclip: read text off the screen, and copy it
#   timeshift:    restore points, to undo a bad change to the system
#   exfatprogs:   Windows-formatted USB sticks;  unar: .rar files;  the rest: video and music
apt install -qq --no-install-recommends \
    wine wine64 wine32:i386 \
    flatpak plasma-discover-backend-flatpak \
    fonts-crosextra-carlito fonts-crosextra-caladea \
    exfatprogs unar \
    libavcodec-extra gstreamer1.0-libav gstreamer1.0-plugins-ugly \
    papirus-icon-theme fonts-inter \
    timeshift \
    kclock simplescreenrecorder kamoso filelight kcolorchooser \
    tesseract-ocr xclip onboard \
    printer-driver-all hplip \
    earlyoom hunspell-en-gb hyphen-en-gb

echo "-- Removing the old kernel"
newest=$(ls /boot/vmlinuz-* | sort -V | tail -1 | sed 's|/boot/vmlinuz-||')
for package in $old_kernels; do
    version=${package#linux-image-}
    [ "$version" = "$newest" ] && continue
    apt purge -qq $(dpkg-query -W -f '${Package} ${db:Status-Status}\n' "linux-*-$version" 2>/dev/null |
        awk '$2 == "installed" { print $1 }')
done

echo "-- Tightening security"
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf        # firewall on: nothing gets in uninvited
# This service listens to the whole network for printers and has had serious
# holes. Modern printers are found without it.
systemctl disable -q cups-browsed.service && systemctl mask -q cups-browsed.service

echo "-- Keeping it running and up to date"
# Never close the desktop itself, only the app that's using the memory.
cat > /etc/default/earlyoom <<'OOM'
EARLYOOM_ARGS="-r 3600 -m 4 -s 10 --avoid '^(plasmashell|kwin_x11|kwin_wayland|Xorg|Xwayland|sddm|sddm-helper|kded5|systemd|dbus-daemon|qemu-system-x86)$'"
OOM
systemctl enable -q earlyoom.service vatayana-app-updates.timer

# New people start with their own first letter as a picture, not KDE's cogwheel.
rm -f /etc/skel/.face /etc/skel/.face.icon

echo "-- Golden folders, to go with the golden sea"
# Papirus has folders in many colours; "folder" is a shortcut to the blue one. Point it at yellow.
find /usr/share/icons/Papirus* -type l \( -lname 'folder-blue*' -o -lname 'user-blue*' \) | while read -r link; do
    yellow=$(readlink "$link" | sed 's/-blue/-yellow/')
    if [ -e "$(dirname "$link")/$yellow" ]; then ln -sf "$yellow" "$link"; fi
done
rm -f /usr/share/icons/Papirus*/icon-theme.cache

echo "-- Plain names for the everyday apps"
# "Files" says more than "Dolphin". These copies are found before the originals, so updates don't
# undo them. Searching for the old name still works, and other languages keep their own names.
mkdir -p /usr/local/share/applications
while IFS='|' read -r app name; do
    original=/usr/share/applications/$app.desktop
    [ -f "$original" ] || { echo "No $original to rename" >&2; exit 1; }
    old=$(sed -n 's/^Name=//p' "$original" | head -1)
    awk -v name="$name" -v old="$old" '
        /^\[/ { main = ($0 == "[Desktop Entry]"); print; if (main) print "X-KDE-Keywords=" old; next }
        main && /^Name=/ { print "Name=" name; next }
        main && /^Name\[en/ { next }
        main && /^X-KDE-Keywords=/ { next }
        main && /^Keywords=/ { sub(/^Keywords=/, "Keywords=" old ";"); keywords = 1 }
        { print }' "$original" > "/usr/local/share/applications/$app.desktop"
done <<'NAMES'
org.kde.dolphin|Files
org.kde.discover|App Store
systemsettings|Settings
org.kde.kcalc|Calculator
org.kde.konsole|Terminal
org.kde.kate|Text Editor
org.kde.gwenview|Photos
org.kde.okular|PDF Reader
org.kde.spectacle|Snipping Tool
org.kde.elisa|Music
org.kde.haruna|Videos
org.kde.ark|Zip Files
org.kde.kdeconnect.app|Phone Connect
org.kde.partitionmanager|Disks
timeshift-gtk|Restore Points
org.kde.kclock|Clock
simplescreenrecorder|Screen Recorder
org.kde.kamoso|Camera
org.kde.filelight|Disk Space
org.kde.kcolorchooser|Colour Picker
NAMES

echo "-- Setting the start-up screen"
theme=/usr/share/plymouth/themes/vatayana
for picture in /usr/share/plymouth/themes/spinner/*.png; do      # the spinner, locks and arrows
    [ -e "$theme/$(basename "$picture")" ] || cp "$picture" "$theme/"
done
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$theme/vatayana.plymouth" 200
update-alternatives --set default.plymouth "$theme/vatayana.plymouth"

echo "-- Making the start-up files for the ISO"
CASPER_GENERATE_UUID=1 update-initramfs -u -k "$newest"
echo "$newest" > /tmp/kernel-version

echo "-- Checking nothing is left out of date"
left=$(apt -s dist-upgrade | grep -c '^Inst' || true)
echo "$left updates left"
[ "$left" = 0 ] || apt -s dist-upgrade | grep '^Inst' | head

echo "-- Tidying up"
rm -f /usr/sbin/policy-rc.d /tmp/build-sources.list
: > /etc/machine-id                   # or every computer would share one identity
rm -f /var/lib/dbus/machine-id && ln -s /etc/machine-id /var/lib/dbus/machine-id
rm -rf /var/lib/apt/lists/* && mkdir -p /var/lib/apt/lists/partial
rm -f /var/log/apt/* /var/log/dpkg.log /var/log/alternatives.log
