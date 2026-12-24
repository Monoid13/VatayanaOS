#!/bin/sh
# Checks an unpacked Vatayana system for mistakes and weak spots.
# Usage: tools/check-system.sh <folder>     (build.sh runs this for you)
set -u
ROOT=$1
bad=0
check() { if [ "$2" = 0 ]; then echo "PASS: $1"; else echo "FAIL: $1"; bad=1; fi; }
none() { [ -z "$2" ]; r=$?; check "$1" $r; [ $r = 0 ] || printf '%s\n' "$2" | head -5; }
has() { [ -e "$ROOT/$2" ] || [ -L "$ROOT/$2" ]; check "$1" $?; }

# The administrator must own the system, or any program could take it over.
none "system files belong to the administrator" "$(stat -c '%u %n' "$ROOT" | grep -v '^0 '; find "$ROOT/etc" "$ROOT/usr" "$ROOT/boot" "$ROOT/opt" -xdev ! -uid 0 -print 2>/dev/null)"
none "no system file can be changed by just anyone" "$(find "$ROOT/etc" "$ROOT/usr" "$ROOT/boot" -xdev ! -type l -perm -0002 ! -perm -1000 -print 2>/dev/null)"
none "no private keys are shipped in the image" "$(find "$ROOT/etc/ssl/private" "$ROOT/etc/ssh" -type f \( -name '*.key' -o -name 'ssh_host_*' \) 2>/dev/null)"
[ ! -s "$ROOT/etc/machine-id" ]; check "each computer will get its own identity" $?
grep -q '^ENABLED=yes' "$ROOT/etc/ufw/ufw.conf"; check "the firewall is on" $?
grep -q '^DEFAULT_INPUT_POLICY="DROP"' "$ROOT/etc/default/ufw"; check "the firewall refuses uninvited connections" $?
grep -q 'Unattended-Upgrade "1"' "$ROOT/etc/apt/apt.conf.d/20auto-upgrades"; check "security updates install themselves" $?
[ "$(readlink "$ROOT/etc/systemd/system/cups-browsed.service")" = /dev/null ]; check "the risky printer-listening service is off" $?
[ "$(readlink "$ROOT/etc/resolv.conf")" = ../run/systemd/resolve/stub-resolv.conf ]; check "network name lookup is set up normally" $?
none "nothing from the build is left behind" "$(ls "$ROOT/usr/sbin/policy-rc.d" "$ROOT/tmp/customise.sh" 2>/dev/null)"
[ "$(ls "$ROOT"/boot/vmlinuz-* | wc -l)" = 1 ]; check "only the newest kernel is installed" $?
[ -L "$ROOT/usr/lib/libreoffice/share/registry" ] && [ -e "$ROOT/etc/libreoffice/registry/vatayana.xcd" ]; check "LibreOffice has all its settings" $?
has "Wine is installed" usr/bin/wine
has "restore points are there" usr/bin/timeshift
for f in install-winapps-tools; do [ "$(stat -c '%a %u' "$ROOT/usr/libexec/vatayana/$f")" = "755 0" ]; check "only the administrator can change $f" $?; done
has "text can be read off the screen" usr/bin/tesseract
has "local Office can be set up" usr/bin/vatayana-local-office
has "older printers have drivers" usr/bin/hp-info
has "a full memory won't freeze the computer" etc/systemd/system/multi-user.target.wants/earlyoom.service
has "apps from Flathub update themselves" etc/systemd/system/timers.target.wants/vatayana-app-updates.timer
[ -x "$ROOT/usr/libexec/vatayana/desktop-guard" ] && [ -e "$ROOT/etc/xdg/autostart/vatayana-desktop-guard.desktop" ] && [ -x "$ROOT/usr/bin/xwininfo" ]; check "a desktop that doesn't appear gets restarted" $?
none "slow computers get time to start every desktop helper" "$(for f in $(grep -l '^TimeoutSec=5' "$ROOT"/usr/lib/systemd/user/*.service); do [ -e "$f.d/50-vatayana.conf" ] || basename "$f"; done)"
has "the Network app is there" usr/bin/vatayana-network
has "there's an on-screen keyboard" usr/bin/onboard
has "the Start menu is there" usr/share/plasma/plasmoids/org.vatayana.start/contents/ui/Menu.qml
has "the window frames are there" usr/share/aurorae/themes/VatayanaDark/decoration.svg
has "the taskbar style is there" usr/share/plasma/desktoptheme/vatayana/widgets/panel-background.svg
has "the sign-in screen is there" usr/share/sddm/themes/vatayana/Main.qml
grep -q '^\[Colors:Window\]' "$ROOT/etc/xdg/kdeglobals"; check "programs know the colours" $?
grep -q '^Icon=firefox$' "$ROOT/usr/local/share/applications/firefox_firefox.desktop"; check "Firefox always has its picture" $?
has "the app store can use Flatpak" usr/bin/flatpak
has "Microsoft 365 launcher is there" usr/bin/vatayana-office
[ "$(stat -c '%a %u' "$ROOT/usr/libexec/vatayana/install-edge")" = "755 0" ]; check "only the administrator can change the Edge installer" $?
grep -q vatayana-word "$ROOT/usr/share/plasma/plasmoids/org.vatayana.start/contents/config/main.xml"; check "Word is pinned to the Start menu" $?
has "the Welcome app is there" usr/bin/vatayana-welcome
[ "$(readlink "$ROOT/etc/alternatives/default.plymouth")" = /usr/share/plymouth/themes/vatayana/vatayana.plymouth ]; check "the start-up screen is Vatayana's" $?
grep -q '^branding: vatayana' "$ROOT/etc/calamares/settings.conf"; check "the installer is Vatayana's" $?
has "Vatayana's icons are there" usr/share/icons/Vatayana/scalable/apps/vatayana-word.svg
grep -q "^Name=Files" "$ROOT/usr/local/share/applications/org.kde.dolphin.desktop"; check "the everyday apps have plain names" $?
none "every desktop entry's program exists" "$(for f in "$ROOT"/usr/share/applications/vatayana-*.desktop; do p=$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' "$f"); [ -x "$ROOT/usr/bin/$p" ] || echo "$f"; done)"
exit $bad
