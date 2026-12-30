#!/bin/sh
# Checks an unpacked Vatayana system for mistakes and weak spots.
# Usage: tools/check-system.sh <folder>     (build.sh runs this for you)
set -u
ROOT=$(cd "$1" && pwd) || exit 1         # the whole path: some checks change to another folder
bad=0
check() { if [ "$2" = 0 ]; then echo "PASS: $1"; else echo "FAIL: $1"; bad=1; fi; }
none() { [ -z "$2" ]; r=$?; check "$1" $r; [ $r = 0 ] || printf '%s\n' "$2" | head -5; }
has() { [ -e "$ROOT/$2" ] || [ -L "$ROOT/$2" ]; check "$1" $?; }
# Where a link ends. A link to a whole path would lead to the computer that builds, so follow it in here.
end() { e=$ROOT/$1; for _i in 1 2 3 4 5; do [ -L "$e" ] || break; l=$(readlink "$e"); case $l in /*) e=$ROOT$l ;; *) e=${e%/*}/$l ;; esac; done; echo "$e"; }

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
none "nothing from the build is left behind" "$(ls "$ROOT/usr/sbin/policy-rc.d" "$ROOT/tmp/customise.sh" "$ROOT/tmp/ready-rules.py" 2>/dev/null)"
[ "$(ls "$ROOT"/boot/vmlinuz-* | wc -l)" = 1 ]; check "only the newest kernel is installed" $?
[ -s "$(end usr/lib/libreoffice/share/registry/main.xcd)" ] && [ -e "$ROOT/usr/lib/libreoffice/share/registry/vatayana.xcd" ]; check "LibreOffice has all its settings" $?
has "Wine is installed" usr/bin/wine
has "restore points are there" usr/bin/timeshift
for f in install-winapps-tools office-box winapps/docker; do [ "$(stat -c '%a %u' "$ROOT/usr/libexec/vatayana/$f")" = "755 0" ]; check "only the administrator can change $f" $?; done
has "text can be read off the screen" usr/bin/tesseract
has "local Office can be set up" usr/bin/vatayana-local-office
[ -x "$ROOT/usr/bin/docker" ] && [ -x "$ROOT/usr/bin/xfreerdp3" ] && ! ls "$ROOT"/etc/systemd/system/*.wants/ | grep -qE '^(docker|containerd)\.'; check "what it needs is there, and stays off until someone uses it" $?
has "older printers have drivers" usr/bin/hp-info
installed() { awk -v RS= -v want=" $* " '{ name = state = ""; for (n = 1; n <= split($0, line, "\n"); n++) { if (line[n] ~ /^Package: /) name = substr(line[n], 10); if (line[n] ~ /^Status: /) state = line[n] } } state ~ / installed$/ && index(want, " " name " ") { print name }' "$ROOT/var/lib/dpkg/status" | sort -u; }
kernel=$(ls "$ROOT"/boot/vmlinuz-* | sed 's|.*/vmlinuz-||')
none "nothing of the older kernels is left" "$(sed -n 's/^Package: \(linux-.*-[0-9][0-9.]*-[0-9][0-9]*\(-generic\)\{0,1\}\)$/\1/p' "$ROOT/var/lib/dpkg/status" | while read -r p; do [ -z "$(installed "$p")" ] || case $p in *-"$kernel"|*-"${kernel%-*}") ;; *) echo "$p" ;; esac; done)"
none "what nobody needs is left out" "$(installed ibus-data bpftrace bpfcc-tools linux-perf trace-cmd sysstat plasma-distro-release-notifier plocate plasma-workspace-wallpapers fonts-ibm-plex designer-qt6)"
[ -e "$ROOT/usr/src/linux-headers-$kernel/Makefile" ] && [ -e "$ROOT/usr/include/stdio.h" ] && [ -x "$ROOT/usr/bin/cpp" ]; check "drivers can still be made on the computer itself" $?
[ -e "$ROOT/usr/share/plasma/emoji/en.dict" ]; check "the emoji window has its words" $?
[ -x "$ROOT/usr/share/update-notifier/notify-reboot-required" ]; check "updates can say that a restart is needed" $?
grep -q 'include if exists <local/notify-send>' "$ROOT/etc/apparmor.d/notify-send" && grep -q GetCapabilities "$ROOT/etc/apparmor.d/local/notify-send" && grep -q ActionInvoked "$ROOT/etc/apparmor.d/local/notify-send"; check "messages can have buttons" $?
[ -x "$ROOT/usr/bin/orca" ] && [ -n "$(find "$ROOT/usr/lib" -name 'libespeak-ng.so.1*' -print -quit)" ]; check "the screen can still be read aloud" $?
[ -x "$ROOT/usr/bin/nano" ] && [ -e "$ROOT/usr/share/wallpapers/Next/metadata.json" ] && [ -e "$ROOT/usr/share/wallpapers/Vatayana" ]; check "an editor for the terminal and the wallpapers are there" $?
units=$ROOT/usr/lib/systemd/user
lib=$ROOT/usr/lib/x86_64-linux-gnu
grep -q -- ' -P /usr/libexec/vatayana/memory-full ' "$ROOT/etc/default/earlyoom" && [ -x "$ROOT/usr/libexec/vatayana/memory-full" ] && LC_ALL=C grep -qa EARLYOOM_PID "$ROOT/usr/bin/earlyoom" &&
    grep -qx 'RuntimeDirectory=vatayana-memory-full' "$ROOT/usr/lib/systemd/system/earlyoom.service.d/50-vatayana.conf" &&
    [ -L "$ROOT/etc/systemd/user/paths.target.wants/vatayana-memory-full.path" ] && [ -e "$units/vatayana-memory-full.path" ] && [ -e "$units/vatayana-memory-full.service" ]; check "a program closed because the memory was full is told" $?
grep -qx 'minimumSpace=2048' "$ROOT/etc/xdg/freespacenotifierrc" && LC_ALL=C grep -qa kcfg_minimumSpace "$lib/qt6/plugins/kf6/kded/freespacenotifier.so" && [ -x "$ROOT/usr/libexec/vatayana/disk-full" ] && [ -e "$units/vatayana-disk-full.service" ]; check "a full disk is noticed in time" $?
snap=$ROOT/usr/share/kwin/scripts/vatayana-snap
grep -q '^vatayana-snapEnabled=true$' "$ROOT/etc/xdg/kwinrc" && [ -e "$snap/metadata.json" ] && [ -e "$snap/contents/ui/main.qml" ] && [ -e "$snap/contents/ui/Panel.qml" ] && [ -e "$snap/contents/ui/snap.js" ] && [ "$(cat "$ROOT"/usr/share/vatayana/lighter/*/kwinrc | grep -c '^vatayana-snapEnabled=false$')" = 2 ]; check "the free side offers the other windows after snapping" $?
indexer=$ROOT/etc/xdg/baloofilerc
grep -qx 'Indexing-Enabled=true' "$indexer" && grep -qx 'only basic indexing=false' "$indexer" && grep -qF 'exclude folders[$e]=$HOME/OneDrive/,$HOME/Vaults/,' "$indexer" && [ -x "$lib/libexec/kf6/baloo_file_extractor" ]; check "search finds words in documents, but leaves OneDrive and locked folders alone" $?
has "clicking an e-mail address leads somewhere" usr/bin/vatayana-email
grep -q '^x-scheme-handler/mailto=thunderbird_thunderbird.desktop;.*vatayana-email.desktop;$' "$ROOT/etc/xdg/mimeapps.list"; check "an e-mail address opens a mail program, or asks" $?
[ -e "$ROOT/etc/fonts/conf.d/30-vatayana-aptos.conf" ] && [ -e "$ROOT/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf" ]; check "Office's font Aptos has a stand-in" $?
none "the helpers for phones and alarms start when they're wanted" "$(for pair in "org.kde.kdeconnect.daemon org.kde.kdeconnect" "org.kde.kclockd-autostart org.kde.kclockd"; do file=${pair% *}
    [ -e "$ROOT/etc/xdg/autostart/$file.desktop" ] && ! grep -q '^X-systemd-skip=true' "$ROOT/etc/xdg/autostart/$file.desktop" &&
    grep -q '^Condition' "$units/app-$(echo "$file" | sed 's/-/\\x2d/g')@autostart.service.d/50-vatayana.conf" && grep -q '^Exec=' "$ROOT/usr/share/dbus-1/services/${pair#* }.service" || echo "$file"; done)"
grep -qx '    export QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000 ;;' "$ROOT/etc/xdg/plasma-workspace/env/vatayana-lighter.sh" && LC_ALL=C grep -qa QT_WAYLAND_FRAME_CALLBACK_TIMEOUT "$lib/libQt6WaylandClient.so.6" &&
    grep -qx 'Environment=QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000' "$units/plasma-plasmashell.service.d/50-vatayana.conf" && [ -e "$units/plasma-plasmashell.service" ]; check "the desktop doesn't stay black on a busy or slow computer" $?
none "slower computers get lighter settings" "$(for f in etc/xdg/plasma-workspace/env/vatayana-lighter.sh usr/share/vatayana/lighter/effects/kdeglobals usr/share/vatayana/lighter/effects/kwinrc usr/share/vatayana/lighter/still/kdeglobals usr/share/vatayana/lighter/still/kwinrc; do [ -e "$ROOT/$f" ] || echo "$f"; done)"
LC_ALL=C grep -qa AnimationDurationFactor "$lib/libkwin.so.6" && [ -e "$lib/qt6/plugins/kwin/effects/configs/kwin_blur_config.so" ]; check "KDE still knows those settings" $?
[ "$(grep -c '^    - "-/usr/libexec/vatayana/trim-encrypted"$' "$ROOT/etc/calamares/modules/shellprocess_fixconkeys_part2.conf")" = 1 ] && grep -q '^dontChroot: false' "$ROOT/etc/calamares/modules/shellprocess_fixconkeys_part2.conf" &&
    awk '/^  - shellprocess@fixconkeys_part2/ { a = NR } /^  - fstab/ { f = NR } /^  - initramfs$/ { i = NR } END { exit !(f && f < a && a < i) }' "$ROOT/etc/calamares/settings.conf"; check "an encrypted SSD hears which parts are empty" $?
has "a full memory won't freeze the computer" etc/systemd/system/multi-user.target.wants/earlyoom.service
has "memory can be compressed when it gets tight" usr/lib/systemd/zram-generator.conf
none "programs find icons quickly" "$(for t in Papirus Papirus-Dark breeze breeze-dark; do d=$ROOT/usr/share/icons/$t; [ -e "$d/icon-theme.cache" ] && [ "$(stat -c %Y "$d/icon-theme.cache")" -ge "$(stat -c %Y "$d")" ] || echo "$t"; done)"
notifier=$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' "$ROOT/etc/xdg/autostart/org.kde.discover.notifier.desktop")
kdes=$ROOT/usr/lib/systemd/user/app-org.kde.discover.notifier@autostart.service.d/50-vatayana.conf
grep -q "^ExecStart=$notifier " "$kdes" && [ -x "$ROOT$notifier" ] && grep -q '^ExecCondition=.*PlasmaDiscoverUpdates.*UseUnattendedUpdates)" = true \]' "$kdes" &&
    LC_ALL=C grep -qa UseUnattendedUpdates "$ROOT$notifier"; check "KDE's message about updates only comes to those who let it install them" $?
[ -L "$ROOT/etc/systemd/user/timers.target.wants/vatayana-tell-updates.timer" ] && [ -e "$ROOT/usr/lib/systemd/user/vatayana-tell-updates.timer" ] &&
    grep -qx 'ExecStart=/usr/libexec/vatayana/tell-updates' "$ROOT/usr/lib/systemd/user/vatayana-tell-updates.service" && [ -x "$ROOT/usr/libexec/vatayana/tell-updates" ] &&
    grep -q 'exec kstart --application vatayana-updates$' "$ROOT/usr/libexec/vatayana/tell-updates" && [ -x "$ROOT/usr/bin/kstart" ] && [ -e "$ROOT/usr/share/applications/vatayana-updates.desktop" ] && [ -x "$ROOT/usr/bin/vatayana-updates" ] && [ -x "$ROOT/usr/bin/notify-send" ] &&
    [ -x "$ROOT/usr/bin/kreadconfig6" ]; check "news of updates still shows, and opens Updates" $?
# Without this, the taskbar can crash while it starts. The file says when it can go.
env=$ROOT/etc/xdg/plasma-workspace/env/vatayana-qml.sh
grep -qx 'export QV4_GC_TIMELIMIT=10000' "$env" && grep -q '^GreeterEnvironment=.*,QV4_GC_TIMELIMIT=10000$' "$ROOT/etc/sddm.conf.d/zz-vatayana.conf" &&
    grep -qxF '. /etc/xdg/plasma-workspace/env/vatayana-qml.sh' "$ROOT/usr/libexec/vatayana/sign-in-screen" && LC_ALL=C grep -qa QV4_GC_TIMELIMIT "$lib/libQt6Qml.so.6"; check "the taskbar can't crash on a slow start" $?
unit=drkonqi-coredump-launcher@.service
grep -qx 'ExecStart=/usr/libexec/vatayana/closed-unexpectedly' "$units/$unit.d/50-vatayana.conf" && grep -q '^ExecStart=.*/drkonqi-coredump-launcher$' "$units/$unit" &&
    [ -x "$ROOT/usr/libexec/vatayana/closed-unexpectedly" ] && [ -x "$ROOT/usr/bin/notify-send" ] && [ -x "$ROOT/usr/bin/kdialog" ] && [ -x "$ROOT/usr/bin/kstart" ] && [ -x "$ROOT/usr/bin/drkonqi-coredump-gui" ] &&
    [ -e "$units/drkonqi-coredump-pickup.service" ] && [ -e "$units/drkonqi-coredump-pickup.service.d/50-vatayana.conf" ]; check "a program that closed unexpectedly is told calmly" $?
grep -qx 'hideApportNotifier=true' "$ROOT/etc/xdg/notificationhelper" && LC_ALL=C grep -qa Apport "$lib/qt6/plugins/kf6/kded/kded_notificationhelper.so"; check "and only once" $?
none "nothing about crashes is sent by itself" "$(ls -d "$ROOT/var/lib/apport/autoreport" 2>/dev/null; grep -rsi '^Sentry=true' "$ROOT/etc/xdg/drkonqirc" "$ROOT/etc/skel/.config/drkonqirc")"
for f in apt-daily-upgrade.service.d/50-vatayana.conf:system vatayana-app-updates.service:apps vatayana-update.service:vatayana; do
    grep -q "^ExecStartPost=-/usr/libexec/vatayana/update-everything fixed ${f#*:}$" "$ROOT/usr/lib/systemd/system/${f%:*}"; check "an update that works later is noticed (${f#*:})" $?; done
# The last file by name wins.
[ "$(for f in "$ROOT"/etc/systemd/system.conf "$ROOT"/usr/lib/systemd/system.conf.d/*.conf "$ROOT"/etc/systemd/system.conf.d/*.conf; do
    sed -n 's/^DefaultTimeoutStopSec=//p' "$f" 2>/dev/null; done | tail -n 1)" = 20s ]; check "one stuck program doesn't hold up switching off" $?
stops() { for f in "$1" "$1".d/*.conf "$ROOT/etc/systemd/system/${1##*/}".d/*.conf; do sed -n 's/^Timeout\(Stop\)\{0,1\}Sec=//p' "$f" 2>/dev/null; done | tail -n 1; }
none "what installs things gets time to finish when switching off" "$(cd "$ROOT/usr/lib/systemd/system" && for u in $({ grep -lE '^Exec(Start|Stop)=.*(apt\.systemd|apt-get|snapd/snapd$|flatpak|fwupd/fwupd$|packagekit|pkcon|timeshift|vatayana-update|update-apps|update-everything|restore-point|unattended|ubuntu-drivers|sbkeysync|udisksd|finalrd)' ./*.service
    ls ./snapd.service ./packagekit.service ./packagekit-offline-update.service ./flatpak-system-helper.service ./ubuntu-drivers.service ./secureboot-db.service ./udisks2.service ./finalrd.service ./apt-daily.service \
        ./apt-daily-upgrade.service ./unattended-upgrades.service ./vatayana-update.service ./vatayana-update-everything.service ./vatayana-app-updates.service ./vatayana-restore-point.service; } 2>&1 | sort -u); do
    stops "$ROOT/usr/lib/systemd/system/${u#./}" | grep -qxE '0|infinity|9[0-9]s?|[0-9]{3,}s?|[0-9]+min' || echo "${u#./}"; done)"
none "the first start needn't work out the rules that keep apps apart" "$(python3 -I "$(dirname "$0")/ready-rules.py" check "$ROOT" 2>&1)"
none "the apps that come with Vatayana update themselves" "$(grep -q '^ExecStartPost=-/usr/libexec/vatayana/update-own-apps$' "$ROOT/usr/lib/systemd/system/apt-daily-upgrade.service.d/50-vatayana.conf" || echo "nothing starts update-own-apps"
    every=$(sed -n 's/^Package: //p' "$ROOT/var/lib/dpkg/status")
    grep -xE '[a-z0-9][a-z0-9+.-]*\*?' "$ROOT/usr/share/vatayana/own-apps" | while read -r app; do
        # shellcheck disable=SC2046
        [ -n "$(installed $(printf '%s\n' "$every" | grep -xE "$(printf '%s' "$app" | sed 's/[+.]/[&]/g; s/\*/.*/')"))" ] || echo "$app isn't installed"; done)"
has "apps from Flathub update themselves" etc/systemd/system/timers.target.wants/vatayana-app-updates.timer
store=$ROOT/usr/local/share/applications/org.kde.discover.desktop
[ "$(grep -cE '^(Actions=Flathub;Snap;.*|Exec=/usr/libexec/vatayana/app-store (%F|flathub|snap))$' "$store")" = 4 ] &&
    [ -e "$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins/discover/flatpak-backend.so" ] && [ -e "$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins/discover/snap-backend.so" ]
check "the App Store can show Flathub, Snap or both" $?
none "the App Store has its first page, and nothing recommends apps" "$(cd "$ROOT" && for f in usr/bin/vatayana-app-store usr/libexec/vatayana/app-store; do [ -x "$f" ] || echo "$f"; done
    f=$(sed -n 's|^FeaturedListingURL=file:///||p' usr/share/discover/featuredurlrc); [ "$(cat "$f")" = "[]" ] || echo "Discover recommends apps: $f"
    grep -qx krunner_appstreamEnabled=false etc/xdg/krunnerrc && [ -e usr/lib/x86_64-linux-gnu/qt6/plugins/kf6/krunner/krunner_appstream.so ] || echo "the Start menu's search recommends apps"
    grep -aq FeaturedListingURL usr/bin/plasma-discover || echo "Discover doesn't read featuredurlrc any more")"
none "slow computers get time to start every desktop helper" "$(for f in $(grep -l '^TimeoutSec=5' "$ROOT"/usr/lib/systemd/user/*.service); do [ -e "$f.d/50-vatayana.conf" ] || basename "$f"; done)"
has "the Network app is there" usr/bin/vatayana-network
none "the Terminal has its own look" "$(for f in usr/share/konsole/$(sed -n 's/^DefaultProfile=//p' "$ROOT/etc/xdg/konsolerc") usr/share/konsole/$(sed -n 's/^ColorScheme=//p' "$ROOT/usr/share/konsole/Vatayana.profile").colorscheme $(sed -n 's|^TabBarUserStyleSheetFile=file:///||p' "$ROOT/etc/xdg/konsolerc"); do [ -s "$ROOT/$f" ] || echo "$f"; done)"
has "there's an on-screen keyboard" usr/bin/plasma-keyboard
has "the Start menu is there" usr/share/plasma/plasmoids/org.vatayana.start/contents/ui/Menu.qml
sea=$ROOT/usr/share/plasma/wallpapers/org.vatayana.sea/contents/ui
none "the sea can move" "$(for f in "$sea/main.qml" "$sea/sea.frag.qsb" "$sea/waves.png" "$ROOT/usr/share/wallpapers/Vatayana/contents/images_dark/3840x2160.jpg" "$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins/plasma5support/dataengine/plasma_engine_powermanagement.so" "$ROOT/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/plasma/plasma5support/qmldir"; do [ -s "$f" ] || echo "$f"; done)"
none "the installer insists on a password" "$(for l in 'allowWeakPasswords: false' 'allowWeakPasswordsDefault: true' '    minLength: 8'; do grep -qx "$l" "$ROOT/etc/calamares/modules/users.conf" || echo "$l"; done; grep -n pwquality "$ROOT/etc/calamares/modules/users.conf")"
has "the window frames are there" usr/share/aurorae/themes/VatayanaDark/decoration.svg
has "the taskbar style is there" usr/share/plasma/desktoptheme/vatayana/widgets/panel-background.svg
none "Firefox has Vatayana's picture" "$(grep -qx Icon=firefox "$ROOT/usr/share/applications/firefox_firefox.desktop" 2>/dev/null || echo "not in its entry")"
none "the apps have the world behind them by day and at night" "$(for t in day night; do for n in 1 2 3 4 5; do for f in $t-$n $t-$n-glass; do [ -s "$ROOT/usr/share/vatayana/world/$f.jpg" ] || echo "$f"; done; done; done)"
has "dark mode has a taskbar of its own" usr/share/plasma/desktoptheme/vatayana-dark/widgets/panel-background.svg
has "the sign-in screen is there" usr/share/sddm/themes/vatayana/Main.qml
grep -q '^\[Colors:Window\]' "$ROOT/etc/xdg/kdeglobals"; check "programs know the colours" $?
grep -q '^Icon=firefox$' "$ROOT/usr/local/share/applications/firefox_firefox.desktop"; check "Firefox always has its picture" $?
none "every app in the Start menu has one of Vatayana's icons" "$(python3 -I "$(dirname "$0")/apps-in-menu.py" "$ROOT" 2>&1)"
has "the app store can use Flatpak" usr/bin/flatpak
has "Microsoft 365 launcher is there" usr/bin/vatayana-office
[ "$(stat -c '%a %u' "$ROOT/usr/libexec/vatayana/install-edge")" = "755 0" ]; check "only the administrator can change the Edge installer" $?
grep -q vatayana-word "$ROOT/usr/share/plasma/plasmoids/org.vatayana.start/contents/config/main.xml"; check "Word is pinned to the Start menu" $?
grep -aq 'Windows and Office' "$ROOT/usr/lib/x86_64-linux-gnu/calamares/modules/pkgselect/libcalamares_viewmodule_pkgselect.so" &&
    grep -A 1 '^"packages.virtmanagerButton":$' "$ROOT/etc/calamares/modules/pkgselect_context.conf" | grep -q 'true: "/usr/libexec/vatayana/office-apps ticked"' &&
    grep -q 'office-apps not-ticked' "$ROOT/etc/calamares/modules/shellprocess_add386arch.conf" &&
    sed -n '/shellprocess@add386arch/,/contextualprocess@pkgselect_action/p' "$ROOT/etc/calamares/settings.conf" | grep -q pkgselect_action &&
    [ -x "$ROOT/usr/libexec/vatayana/office-apps" ]; check "the installer asks about Windows and Office" $?
none "Word and the others show, and only through their links" "$(for app in word excel powerpoint outlook onedrive teams; do
    [ ! -e "$ROOT/usr/share/applications/vatayana-$app.desktop" ] || echo "$app is in /usr/share/applications"
    [ -L "$ROOT/usr/local/share/applications/vatayana-$app.desktop" ] && [ -e "$ROOT/usr/local/share/applications/vatayana-$app.desktop" ] || echo "$app has no link"; done)"
has "the Welcome app is there" usr/bin/vatayana-welcome
[ -x "$ROOT/usr/bin/vatayana-calculator" ] && [ -e "$ROOT/usr/share/vatayana/vatayana_calculator.py" ] && grep -q '^X-KDE-Shortcuts=Calculator$' "$ROOT/usr/share/applications/vatayana-calculator.desktop"; check "the calculator is there, also for the calculator key" $?
[ "$(chroot "$ROOT" sh -c 'echo "{\"text\": \"x² = 9\", \"style\": [\".\", \",\", 4]}" | setpriv --reuid=65534 --regid=65534 --clear-groups /usr/libexec/vatayana/algebra' 2> /dev/null | grep -c '"text": "x = \(3\|\\u22123\)"')" = 2 ]; check "the calculator can solve an equation" $?
[ -x "$ROOT/usr/bin/vatayana-notes" ] && grep -q '^application/x-vatayana-note=vatayana-notes.desktop$' "$ROOT/etc/xdg/mimeapps.list" && chroot "$ROOT" python3 -c 'import xlwt' 2> /dev/null; check "Notes is there, opens its files and can make Excel files" $?
none "there's one calculator in the Start menu" "$(grep -l '^Categories=.*Calculator;' "$ROOT"/usr/share/applications/*.desktop | grep -v '/vatayana-calculator.desktop$' | while read -r f; do
    grep -qs '^NoDisplay=true' "$ROOT/usr/local/share/applications/${f##*/}" "$f" || echo "$f"; done)"
none "the apps' shared Python is ready to use" "$(for f in "$ROOT"/usr/share/vatayana/*.py; do ls "$ROOT/usr/share/vatayana/__pycache__/$(basename "$f" .py)".cpython-*.pyc > /dev/null 2>&1 || basename "$f"; done)"
has "the manual is there" usr/share/vatayana/manual.md
has "updates wait for a cable, or a connection without a data limit" usr/libexec/vatayana/good-time
has "one button updates everything" usr/libexec/vatayana/update-everything
[ "$(readlink "$ROOT/etc/alternatives/default.plymouth")" = /usr/share/plymouth/themes/vatayana/vatayana.plymouth ]; check "the start-up screen is Vatayana's" $?
grep -q '^branding: vatayana' "$ROOT/etc/calamares/settings.conf"; check "the installer is Vatayana's" $?
has "Vatayana's icons are there" usr/share/icons/Vatayana/scalable/apps/vatayana-word.svg
none "the taskbar's signs are there in both modes" "$(for t in Vatayana Vatayana-Dark; do for i in audio-volume-high audio-volume-muted network-wireless-connected-80 network-wired-activated network-disconnected battery-050 battery-050-charging-profile-balanced notification-active arrow-up; do [ -s "$ROOT/usr/share/icons/$t/scalable/status/$i-symbolic.svg" ] || echo "$t: $i"; done; done)"
grep -q "^ForegroundNormal=11,35,80" "$ROOT/usr/share/plasma/desktoptheme/vatayana/colors"; check "the light taskbar has dark blue text" $?
grep -q "^PreferTextIcon=True" "$ROOT/etc/xdg/fcitx5/conf/classicui.conf"; check "the Chinese sign on the taskbar is text" $?
none "every setting has its own picture" "$(for t in Vatayana Vatayana-Dark; do l=$ROOT/usr/share/icons/$t/scalable/links; [ -n "$(find "$l" -type l -print -quit 2>/dev/null)" ] || echo "no links in $t"; find "$l" -xtype l 2>/dev/null; done)"
grep -q "^Name=Files" "$ROOT/usr/local/share/applications/org.kde.dolphin.desktop"; check "the everyday apps have plain names" $?
for pair in "org.kde.dolphin;Dolphin" "org.kde.kwrite;KWrite" "org.kde.okular;Okular" "org.kde.spectacle;Screenshot"; do
    grep -q "^Keywords=.*;${pair#*;};\|^Keywords=${pair#*;};" "$ROOT/usr/local/share/applications/${pair%%;*}.desktop"; check "search finds ${pair#*;}" $?
done
grep -q '^application/pdf=vatayana-open-pdf.desktop;okular' "$ROOT/etc/xdg/mimeapps.list" && [ -x "$ROOT/usr/bin/vatayana-open-pdf" ] && [ -e "$ROOT/usr/share/applications/okularApplication_pdf.desktop" ]; check "PDF files open in Firefox" $?
none "Kate's Projects can't run a stranger's program" "$(find "$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins" -name '*kateprojectplugin*'; grep -q "/kateprojectplugin.so$" "$ROOT/var/lib/dpkg/diversions" || echo "it can come back")"
none "the readers with known holes are off" "$(find "$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins" -name '*kimg_exr*' -o -name '*exrthumbnail*' -o -name '*Generator_fax*')$(for p in qt6/plugins/imageformats/kimg_exr.so qt6/plugins/okular_generators/okularGenerator_fax.so; do grep -qx "/usr/lib/x86_64-linux-gnu/$p" "$ROOT/var/lib/dpkg/diversions" || echo "$p can come back"; done)"
none "everything under Where is it? can be opened" "$(sed -n '/^WHERE = \[/,/^\]/s/.*, ("\([a-z-]*\)".*/\1/p' "$ROOT/usr/bin/vatayana-welcome" | grep -vx safety | while read -r p; do [ -e "$ROOT/usr/bin/$p" ] || echo "$p"; done)"
has "Wi-Fi can be chosen from Welcome" usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/applets/org.kde.plasma.networkmanagement.so
[ -n "$(find "$ROOT/usr/lib" -name 'libfuse.so.2*')" ]; check "older AppImage files can be opened" $?
grep -q '<message xml:lang="de">' "$ROOT/usr/share/polkit-1/actions/org.vatayana.go-back.policy"; check "password boxes speak the person's language" $?
grep -q '^@include vatayana-sign-in' "$ROOT/etc/pam.d/sddm" && [ -e "$ROOT/etc/pam.d/vatayana-sign-in" ]; check "the sign-in screen takes a PIN, a finger or a password" $?
grep -q '^@include common-auth' "$ROOT/etc/pam.d/vatayana-sign-in"; check "the password always works" $?
! grep -q pam_fprintd "$ROOT/etc/pam.d/common-auth"; check "other password boxes don't wait for a finger" $?
none "only the administrator can change what runs as the administrator" "$(for f in pin-service set-pin check-pin after-update switch-on link-icons update-everything update-apps good-time windows-beside windows-drive ntfsresize start-up-files before-install install-language firewall disk-password trim-encrypted teach-key phone-icon start-phone-helper memory-full start-up-menu/linux-boot-prober start-up-order start-up-windows start-up-theme update-own-apps; do [ "$(stat -c '%a %u' "$ROOT/usr/libexec/vatayana/$f")" = "755 0" ] || echo "$f"; done)"
[ -x "$ROOT/etc/shadow-maint/userdel-post.d/vatayana-pin" ] && grep -qa '/etc/shadow-maint/userdel-post.d' "$ROOT/usr/sbin/userdel"; check "a deleted account's PIN goes too" $?
[ -e "$ROOT/usr/share/mime/application/onenote.xml" ] && [ -e "$ROOT/usr/share/applications/vatayana-only-windows.desktop" ]; check "files for Windows apps are explained" $?
has "PINs are checked" etc/systemd/system/sockets.target.wants/vatayana-pin.socket
has "Vatayana updates itself" etc/systemd/system/timers.target.wants/vatayana-update.timer
none "the list for updates matches the files" "$(cd "$ROOT" && sha256sum --quiet -c usr/share/vatayana/manifest 2>&1)"
shell=usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen
grep -q vatayana "$ROOT/$shell/LockScreen.qml" && [ -e "$ROOT/$shell/LockScreen.kde.qml" ] && grep -q "^/$shell/LockScreen.qml$" "$ROOT/var/lib/dpkg/diversions"; check "the lock screen is Vatayana's, and stays so after updates" $?
none "nothing from the older KDE is still used" "$(grep -rlE 'PyQt5|QtGraphicalEffects|k(read|write)config5|systemsettings5|import org\.kde\.[a-z.]* 2\.[0-9]' "$ROOT"/usr/bin/vatayana-* "$ROOT/usr/share/vatayana" "$ROOT"/usr/share/plasma/plasmoids/org.vatayana.* "$ROOT/usr/share/sddm/themes/vatayana" "$ROOT/$shell")"
none "every language is there" "$(for l in zh_CN es fr de; do [ -e "$ROOT/usr/share/locale/$l/LC_MESSAGES/vatayana.mo" ] || echo "$l"; done)"
grep -qsx 'uri=http://connectivity-check.ubuntu.com/' "$ROOT"/usr/lib/NetworkManager/conf.d/*.conf && grep -qs '^\[Event/CaptivePortal\]$' "$ROOT/usr/share/knotifications6/networkmanagement.notifyrc"; check "sign-in pages of public Wi-Fi are noticed" $?
grep -q '^\[Event/LimitedConnectivity\]$' "$ROOT/usr/share/knotifications6/networkmanagement.notifyrc" && grep -q '^\[Event/LimitedConnectivity\]$' "$ROOT/etc/xdg/networkmanagement.notifyrc"; check "a limited connection doesn't nag" $?
[ "$(stat -c '%a %u' "$ROOT/usr/lib/recovery-mode/options/vatayana-password")" = "755 0" ] && [ -x "$ROOT/usr/lib/recovery-mode/recovery-menu" ] && [ -x "$ROOT/usr/bin/whiptail" ] &&
    LC_ALL=C grep -qa -- 'read new token from stdin' "$ROOT/usr/bin/passwd"; check "a forgotten password can be changed from the recovery menu" $?
! grep -qsE '^ *GRUB_DISABLE_RECOVERY=.?true' "$ROOT/etc/default/grub" "$ROOT"/etc/default/grub.d/*.cfg; check "the start-up menu offers the recovery menu" $?
has "Windows beside Vatayana is noticed" etc/systemd/system/multi-user.target.wants/vatayana-windows-beside.service
[ "$(readlink "$ROOT/usr/sbin/ntfsresize")" = ../libexec/vatayana/ntfsresize ] && [ -x "$ROOT/usr/sbin/ntfsresize.real" ]; check "a sleeping Windows is never made smaller" $?
grep -q '^ntfs_drivers=ntfs$' "$ROOT/etc/udisks2/mount_options.conf"; check "a sleeping Windows is only opened to read" $?
grep -q '^/usr/libexec/vatayana/before-install ' "$ROOT/usr/bin/calamares-launch-normal"; check "the installer looks at Windows first" $?
grep -q '^QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000 QT_QUICK_BACKEND=software QV4_GC_TIMELIMIT=10000 calamares$' "$ROOT/usr/bin/calamares-launch-normal" && grep -q '^GreeterEnvironment=.*QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000' "$ROOT/etc/sddm.conf.d/zz-vatayana.conf"; check "the installer and the sign-in screen don't draw non-stop" $?
grep -q "target_env_call(\['locale-gen', '--keep-existing'\])" "$ROOT/usr/lib/x86_64-linux-gnu/calamares/modules/localecfg/main.py" && grep -q -- '--keep-existing)' "$ROOT/usr/sbin/locale-gen" &&
    [ -s "$ROOT/usr/lib/locale/locale-archive" ]; check "the installer keeps the languages that are ready" $?
grep -q '^grubInstall: "/usr/libexec/vatayana/start-up-files"' "$ROOT/etc/calamares/modules/bootloader.conf" && grep -q '^installEFIFallback: false' "$ROOT/etc/calamares/modules/bootloader.conf"; check "external drives get their own start-up files" $?
[ -n "$(find "$ROOT"/usr/lib/modules/*/kernel/drivers/pci/controller -name 'vmd.ko*' 2>/dev/null)" ]; check "disks behind Intel VMD can be seen" $?
grep -q '^GRUB_DISABLE_OS_PROBER=false' "$ROOT/etc/default/grub.d/50-vatayana.cfg" && [ -x "$ROOT/usr/bin/os-prober" ] && [ -x "$ROOT/usr/bin/efibootmgr" ]; check "the start-up menu looks for Windows" $?
none "the start-up menu has its pictures" "$(cd "$ROOT/usr/share/grub/themes/vatayana-start" && for f in $(sed -n 's/^+ image.* file = "\([^"]*\)".*/\1/p; s/^desktop-image: "\(.*\)"/\1/p' theme.txt) title.pf2 small.pf2 card_c.png chosen_c.png icons/vatayana.png icons/windows.png icons/more.png icons/os.png; do [ -s "$f" ] || echo "$f"; done)"
none "Bluetooth is ready" "$(for f in etc/systemd/system/bluetooth.target.wants/bluetooth.service etc/systemd/system/dbus-org.bluez.service; do [ -L "$ROOT/$f" ] || echo "$f"; done
    for f in usr/libexec/bluetooth/bluetoothd usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/applets/org.kde.plasma.bluetooth.so usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/kcms/systemsettings/kcm_bluetooth.so \
        usr/bin/bluedevil-wizard usr/lib/x86_64-linux-gnu/spa-0.2/bluez5/libspa-bluez5.so usr/lib/firmware/intel usr/lib/firmware/rtl_bt usr/lib/firmware/qca usr/lib/firmware/mediatek; do [ -e "$ROOT/$f" ] || echo "$f"; done
    [ -n "$(find "$ROOT"/usr/lib/modules/*/kernel/drivers/bluetooth -name 'btusb.ko*' 2>/dev/null)" ] || echo btusb; grep -hE '^ *AutoEnable *= *false' "$ROOT/etc/bluetooth/main.conf")"
grep -q '^Name\[zh_CN\]=文件$' "$ROOT/usr/local/share/applications/org.kde.dolphin.desktop"; check "everyday apps have plain names in other languages" $?
none "there are no games" "$(ls "$ROOT/usr/games" 2>/dev/null; sed -n '/^Package: \(kpat\|kmines\|ksudoku\|kmahjongg\|neochat\)$/p' "$ROOT/var/lib/dpkg/status")"
none "the installer has no donation or debug buttons" "$(grep -h '^showDonateUrl\|^[^#]*calamares -D' "$ROOT/etc/calamares/modules/welcome.conf" "$ROOT/usr/bin/calamares-launch-normal")"
[ -e "$ROOT/usr/share/fcitx5/inputmethod/pinyin.conf" ] && [ -e "$ROOT/usr/share/applications/fcitx5-wayland-launcher.desktop" ] && [ -e "$ROOT/etc/xdg/plasma-workspace/env/vatayana-typing.sh" ]; check "Chinese can be typed" $?
grep -q '^Allow Overriding System XKB Settings=False' "$ROOT/etc/xdg/fcitx5/conf/wayland.conf"; check "Chinese typing leaves the other keyboards alone" $?
grep -q '^_launch=Meta+Space$' "$ROOT/etc/skel/.config/kglobalshortcutsrc" && [ -x "$ROOT/usr/libexec/vatayana/next-language" ]; check "Windows+Space goes to the next language" $?
none "every language that can be added has its locale and its keyboard" "$(grep -v '^#' "$ROOT/usr/share/vatayana/languages" | while read -r code locale keys _; do
    base=${locale%@*}; case $locale in *@*) at=@${locale#*@} ;; *) at= ;; esac
    grep -qE "^$base(\.UTF-8)?$at UTF-8" "$ROOT/usr/share/i18n/SUPPORTED" && grep -qE "^  ${keys%:*} " "$ROOT/usr/share/X11/xkb/rules/evdev.lst" &&
    { [ "$keys" = "${keys#*:}" ] || grep -qE "^  ${keys#*:} +${keys%:*}: " "$ROOT/usr/share/X11/xkb/rules/evdev.lst"; } || echo "$code"; done)"
has "a drive is offered for backups when it's plugged in" usr/lib/udev/rules.d/90-vatayana-backup.rules
has "backups go on by themselves" etc/systemd/user/timers.target.wants/vatayana-backup-check.timer
[ -x "$ROOT/usr/bin/kup-daemon" ] && [ -x "$ROOT/usr/bin/kup-filedigger" ] && [ -x "$ROOT/usr/bin/bup" ]; check "files can be backed up and brought back" $?
[ "$(stat -c '%a %u' "$ROOT/usr/local/bin/bup")" = "755 0" ] && grep -q core.hooksPath "$ROOT/usr/local/bin/bup" && grep -q '^exec /usr/bin/bup ' "$ROOT/usr/local/bin/bup"; check "a backup drive can't bring programs that start by themselves" $?
conf=$ROOT/etc/calamares/modules/partition.conf
awk '/"vatayana_boot"/ { b = 1 } b && /noEncrypt: true/ { n = 1 } b && /onlyPresentWithEncryption: true/ { o = 1 } /"vatayana"$/ { exit } END { exit !(b && n && o) }' "$conf"; check "an encrypted system gets its own /boot that isn't encrypted" $?
[ "$(grep -c '^directoryFilesystemRestrictions:' "$conf")" = 1 ] && grep -q 'directory: "/boot"' "$conf"; check "the installer warns about an encrypted system without its own /boot" $?
! grep -q '^preCheckEncryption: *true' "$conf" && ! grep -q '^enableLuksAutomatedPartitioning: *false' "$conf"; check "encryption is offered, and not ticked" $?
none "the installer explains encryption in every language" "$(for l in en de es fr zh_CN; do [ -s "$ROOT/usr/share/calamares/lang/calamares_$l.qm" ] || echo "$l"; done)"
LC_ALL=C grep -qa 'En&crypt system' "$ROOT/usr/lib/x86_64-linux-gnu/calamares/modules/partition/libcalamares_viewmodule_partition.so" &&
    LC_ALL=C grep -qa 'This storage device has %1 on it. What would you like to do?<br/>You will be able' "$ROOT/usr/lib/x86_64-linux-gnu/calamares/modules/partition/libcalamares_viewmodule_partition.so"; check "the installer still says what we translate" $?
[ -x "$ROOT/usr/share/initramfs-tools/hooks/vatayana-disk-password" ] && [ -x "$ROOT/usr/share/initramfs-tools/hooks/cryptroot" ] && [ -x "$ROOT/usr/lib/cryptsetup/askpass" ]; check "the disk password is asked for in plain words" $?
has "files can be copied from Windows" usr/bin/vatayana-from-windows
none "folders can be locked" "$(for f in usr/bin/gocryptfs usr/lib/x86_64-linux-gnu/qt6/plugins/kf6/kded/plasmavault.so usr/bin/dbus-send; do [ -e "$ROOT/$f" ] || echo "$f"; done)"
pages=$ROOT/usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/kcms/systemsettings
none "Vatayana's own pages are in Settings" "$(for f in "$(dirname "$0")"/settings-pages/*.desktop; do
    app=$(basename "$f" .desktop); so=$pages/vatayana_$(echo "$app" | tr - _).so
    [ -s "$so" ] && [ "$(stat -c %a "$so")" = 644 ] && [ -x "$ROOT/usr/bin/vatayana-$app" ] || echo "$app: not there"
    for lib in $(LC_ALL=C grep -aoE 'lib(python3|KF6KCM|Qt6W)[A-Za-z0-9.]*\.so\.[0-9.]+' "$so" | sort -u); do [ -e "$ROOT/usr/lib/x86_64-linux-gnu/$lib" ] || echo "$app: $lib"; done
    grep -qx "X-KDE-System-Settings-Category=$(sed -n 's/^X-KDE-System-Settings-Parent-Category=//p' "$f")" "$ROOT"/usr/share/systemsettings/categories/*.desktop || echo "$app: its place in Settings"
    LC_ALL=C grep -qaF "$(sed -n 's/^Name=//p' "$f")" "$so" || echo "$app: make.py wasn't run again"; done)"
[ -e "$ROOT/usr/share/language-selector/data/pkg_depends" ] && [ -e "$ROOT/usr/lib/python3/dist-packages/language_support_pkgs.py" ] && [ -e "$ROOT/usr/share/iso-codes/json/iso_639-3.json" ]; check "it's known which packages belong to a language" $?
has "OneDrive can appear in Files" usr/bin/rclone
none "every desktop entry's program exists" "$(for f in "$ROOT"/usr/share/applications/vatayana-*.desktop "$ROOT"/usr/share/vatayana/office/*.desktop; do p=$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' "$f"); case $p in /*) ;; *) p=/usr/bin/$p ;; esac; [ -x "$ROOT$p" ] || echo "$f"; done)"
# The last file by name wins, wherever it is.
userns=$(for f in "$ROOT"/etc/sysctl.d/*.conf "$ROOT"/usr/lib/sysctl.d/*.conf; do echo "${f##*/} $f"; done | LC_ALL=C sort | while read -r _ f; do
    sed -n 's/^kernel\.apparmor_restrict_unprivileged_userns *= *//p' "$f"; done | tail -n 1)
[ "$userns" = 1 ]; check "programs can't pretend to be the administrator to attack the kernel" $?
grep -q '^vatayana ssh-ed25519 ' "$ROOT/usr/share/vatayana/update-key.pub" 2>/dev/null && [ -x "$ROOT/usr/bin/ssh-keygen" ]; check "updates can be checked for their signature" $?
none "nobody can sign in over the network" "$(ls "$ROOT/usr/sbin/sshd" 2>/dev/null)"
none "no account comes with a password" "$(awk -F: '$2 !~ /^[!*]/ { print $1 }' "$ROOT/etc/shadow")"
none "nothing runs as the administrator without a password" "$(grep -rs '^[^#]*NOPASSWD' "$ROOT/etc/sudoers" "$ROOT/etc/sudoers.d"; grep -ls '<allow_[a-z]*>yes' "$ROOT"/usr/share/polkit-1/actions/org.vatayana.*.policy | grep -v windows-beside)"
none "all software sources are checked for their signature" "$(grep -rsiE '^[^#]*(trusted *[=:] *yes|allow-(insecure|weak)[^ ]* *[=:] *yes|AllowUnauthenticated.*(true|1))' "$ROOT/etc/apt")"
[ -e "$ROOT/usr/lib/udev/rules.d/91-vatayana-usb.rules" ] && [ -x "$ROOT/usr/bin/findmnt" ] && [ -x "$ROOT/usr/bin/lsblk" ] && [ -x "$ROOT/usr/bin/xargs" ]; check "a copy to a USB drive isn't called finished long before it is" $?
grep -q '^NumLock=0$' "$ROOT/etc/xdg/kcminputrc"; check "the number pad types numbers from the start" $?
grep -q '^VolumeStep=2$' "$ROOT/etc/xdg/plasmaparc" && grep -q '^RepeatDelay=500$' "$ROOT/etc/xdg/kcminputrc" && grep -q '^RepeatRate=30$' "$ROOT/etc/xdg/kcminputrc" && grep -q '^DoubleClickInterval=500$' "$ROOT/etc/xdg/kdeglobals" &&
    grep -qrsi VolumeStep "$ROOT/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/plasma/private/volume"; check "volume, held keys and double-clicks go in Windows' steps" $?
python3 -I -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))["policies"]["DisableTelemetry"] is not True)' "$ROOT/etc/firefox/policies/policies.json"; check "Firefox sends no usage data" $?
grep -qx snap "$ROOT/etc/skel/.hidden"; check "the apps' own folder isn't in the way in a new account" $?
none "a new account isn't converted from old settings" "$(for file in "$ROOT"/usr/share/kconf_update/*.upd; do name=$(basename "$file")
    [ "$name" = gtkconfig.upd ] || sed -n 's/^Id=//p' "$file" | while read -r id; do
        grep -A1 -xF "[$name]" "$ROOT/etc/skel/.config/kconf_updaterc" | sed -n 's/^done=//p' | tr ',' '\n' | grep -qxF "$id" || echo "$name $id"; done; done)"
grep -qx 'Exec=/bin/false' "$ROOT/usr/local/share/dbus-1/services/org.kde.kglobalaccel.service"; check "KDE 5's helper for shortcuts can't wipe them" $?
grep -q '^activate application launcher=.*Meta+S.*Meta+Q.*,' "$ROOT/etc/skel/.config/kglobalshortcutsrc"; check "Windows+S and Windows+Q open the search" $?
swipes=$ROOT/usr/share/kwin/scripts/vatayana-gestures
grep -q '^vatayana-gesturesEnabled=true$' "$ROOT/etc/xdg/kwinrc" && [ -e "$swipes/metadata.json" ] && [ -e "$swipes/contents/ui/main.qml" ] &&
    grep -qa SwipeGestureHandler "$ROOT"/usr/lib/x86_64-linux-gnu/libkwin.so.6; check "three fingers on a touchpad show the windows or the desktop" $?
keys=$ROOT/usr/share/kwin/scripts/vatayana-keys
shortcuts=$ROOT/etc/skel/.config/kglobalshortcutsrc
grep -q '^vatayana-keysEnabled=true$' "$ROOT/etc/xdg/kwinrc" && [ -e "$keys/metadata.json" ] && grep -q ShortcutHandler "$keys/contents/ui/main.qml" &&
    grep -q '^Vatayana Snap Up=Meta+Up,' "$shortcuts" && ! grep -q '^Window M[a-z]*=Meta+\(Up\|Down\),' "$shortcuts"; check "Windows and the arrows snap windows as on Windows" $?
grep -A1 '^\[Desktops\]$' "$ROOT/etc/xdg/kwinrc" | grep -qx 'Rows=1' && [ -e "$ROOT/usr/share/plasma/plasmoids/org.vatayana.taskview/contents/ui/main.qml" ] &&
    [ "$(cat "$ROOT"/usr/share/plasma/look-and-feel/org.vatayana.*/contents/layouts/*.js | grep -c 'addWidget("org.vatayana.taskview")')" = 3 ]; check "new desktops stand side by side, and every taskbar has a button for them" $?
[ -x "$ROOT/usr/libexec/vatayana/new-shortcuts" ] && [ -e "$ROOT/etc/skel/.config/vatayana-shortcuts" ] &&
    [ -e "$ROOT/usr/lib/systemd/user/app-vatayana\\x2dshortcuts@autostart.service.d/once.conf" ] &&
    grep -qx 'Exec=/usr/libexec/vatayana/new-shortcuts' "$ROOT/etc/xdg/autostart/vatayana-shortcuts.desktop"; check "older accounts get the new shortcuts once" $?
# KDE asks the desktop entry for its keys. These programs are what the keys open.
none "the keys for mail, the browser and Files open something" "$(for p in systemsettings gtk-launch xdg-settings vatayana-office dolphin dbus-send; do [ -x "$ROOT/usr/bin/$p" ] || echo "$p"; done
    grep -q '^X-KDE-GlobalShortcutType=Service$' "$ROOT/usr/share/kglobalaccel/vatayana-keys.desktop" || echo vatayana-keys.desktop)"
grep -q '^ *fkeys:basic_13-24' "$ROOT/usr/share/X11/xkb/rules/evdev" && grep -q 'fkeys:basic_13-24,vatayana:copilot' "$ROOT/etc/xdg/plasma-workspace/env/vatayana-copilot.sh" &&
    grep -q 'vatayana:copilot = +vatayana(copilot)' "$ROOT/etc/xkb/rules/evdev" && [ -e "$ROOT/etc/xkb/symbols/vatayana" ] &&
    grep -q '^activate application launcher=.*Meta+Shift+F23.*,' "$shortcuts"; check "the Copilot key opens the search" $?
grep -q '<allow_active>auth_admin\(_keep\)\?</allow_active>' "$ROOT/usr/share/polkit-1/actions/org.vatayana.teach-key.policy" &&
    [ "$(grep -c '<allow_\(any\|inactive\)>no<' "$ROOT/usr/share/polkit-1/actions/org.vatayana.teach-key.policy")" = 2 ] &&
    grep -q 'exec.path">/usr/libexec/vatayana/teach-key<' "$ROOT/usr/share/polkit-1/actions/org.vatayana.teach-key.policy"; check "listening for a key asks for the password" $?
[ "$(stat -c '%a %u' "$ROOT/usr/share/vatayana/vatayana_teach.py")" = "644 0" ] && [ -x "$ROOT/usr/bin/systemd-hwdb" ] && [ -x "$ROOT/usr/bin/udevadm" ] &&
    grep -q 'IMPORT{builtin}="hwdb .evdev:atkbd:$attr{\[dmi/id\]modalias}' "$ROOT/usr/lib/udev/rules.d/60-evdev.rules" &&
    grep -q 'IMPORT{builtin}="hwdb --subsystem=input --lookup-prefix=evdev:"' "$ROOT/usr/lib/udev/rules.d/60-evdev.rules" &&
    grep -q '^ExecStart=systemd-hwdb --usr update$' "$ROOT/usr/lib/systemd/system/systemd-hwdb-update.service.d/50-vatayana.conf"; check "a taught key is found again after a restart" $?
none "no key is taught yet, and nobody may listen to the keyboard" "$(ls "$ROOT"/etc/udev/hwdb.d/*vatayana* "$ROOT/etc/udev/hwdb.bin" 2>/dev/null; sed -n 's/^input:.*:\([^:][^:]*\)$/\1/p' "$ROOT/etc/group")"
grep -q '"X-Plasma-DBusActivationService": "org.kde.kdeconnect"' "$ROOT/usr/share/plasma/plasmoids/org.kde.kdeconnect/metadata.json" &&
    python3 -I -m json.tool "$ROOT/usr/share/plasma/plasmoids/org.kde.kdeconnect/metadata.json" > /dev/null &&
    grep -q '^DPkg::Post-Invoke .*/phone-icon ' "$ROOT/etc/apt/apt.conf.d/52vatayana"; check "the phone icon only comes with a phone" $?
# KDE's programs start the helper for phones by this name. /usr/local comes before /usr.
phone=$ROOT/usr/local/share/dbus-1/services/org.kde.kdeconnect.service
[ -x "$ROOT/usr/bin/kdeconnectd" ] && [ -x "$ROOT/usr/bin/pgrep" ] && grep -qx 'Name=org.kde.kdeconnect' "$phone" && grep -qx 'Exec=/usr/libexec/vatayana/start-phone-helper' "$phone" &&
    grep -q '^Exec=.*kdeconnectd$' "$ROOT/usr/share/dbus-1/services/org.kde.kdeconnect.service"; check "the helper for phones only starts for a phone" $?
every=$ROOT/usr/share/plasma/layout-templates/org.vatayana.everyscreen
grep -q '"KPackageStructure": "Plasma/LayoutTemplate"' "$every/metadata.json" && [ -s "$every/contents/layout.js" ] && grep -q "loadTemplate('org.vatayana.everyscreen')" "$keys/contents/ui/main.qml" &&
    grep -q 'name="pinnedWith"' "$ROOT/usr/share/plasma/plasmoids/org.vatayana.start/contents/config/main.xml" && ! grep -qs EveryScreen "$ROOT/etc/xdg/vatayanarc"; check "a taskbar on every screen can be chosen, and isn't at first" $?
none "the firewall has no way in at first" "$(grep -hs '^### tuple' "$ROOT/etc/ufw/user.rules" "$ROOT/etc/ufw/user6.rules"; ls "$ROOT/var/lib/vatayana/firewall.json" "$ROOT/var/lib/vatayana/phones-at-home" 2>/dev/null)"
wants=$ROOT/etc/systemd/system/multi-user.target.wants
[ -L "$wants/ufw.service" ] && [ -L "$wants/vatayana-firewall.service" ] && [ -L "$wants/vatayana-firewall.path" ] && [ -e "$ROOT/usr/lib/systemd/system/vatayana-firewall.service" ] && [ -e "$ROOT/usr/lib/systemd/system/vatayana-firewall.path" ] &&
    grep -q '<allow_active>auth_admin</allow_active>' "$ROOT/usr/share/polkit-1/actions/org.vatayana.firewall.policy" && [ "$(stat -c '%a %u' "$ROOT/usr/share/vatayana/vatayana_firewall.py")" = "644 0" ]; check "home and public networks are told apart" $?
# NetworkManager ignores it without a word if someone else could change it.
[ "$(stat -c '%a %u %g' "$ROOT/usr/lib/NetworkManager/dispatcher.d/50-vatayana-firewall")" = "755 0 0" ] && [ -x "$ROOT/usr/bin/nmcli" ] && [ -x "$ROOT/usr/sbin/ip" ] && [ -x "$(end usr/sbin/ip6tables-restore)" ]; check "the firewall hears of another network" $?
# KDE's window and ours work together only as long as ufw names its parts like this.
grep -q -- '-A INPUT -j ufw${type}-before-input' "$ROOT/usr/lib/ufw/ufw-init-functions" && [ -x "$ROOT/usr/lib/x86_64-linux-gnu/libexec/kde_ufw_plugin_helper.py" ] && [ -e "$ROOT/usr/share/polkit-1/actions/org.kde.ufw.policy" ]; check "ufw has the places where our rules go" $?
# A quicker start. The first compares ours with systemd's own file, in case that changes one day.
ours=$ROOT/etc/systemd/system/systemd-user-sessions.service
[ "$(grep -v '^#' "$ours" | grep .)" = "$(grep -v '^#' "$ROOT/usr/lib/systemd/system/systemd-user-sessions.service" | grep . | sed '/^After=/s/ network\.target//')" ]; check "the sign-in screen doesn't wait for the network" $?
none "no helper starts for nothing" "$(for u in rsyslog lm-sensors e2scrub_reap; do ls "$ROOT/etc/systemd/system/multi-user.target.wants/$u.service" 2>/dev/null; done)"
# The start of the live system makes casper.log, and the disc brings its own files.
none "the installer's last step finds the files it copies" "$(for f in $(sed -n 's/^cp \(\/var\/[^ ]*\) .*/\1/p' "$ROOT/usr/bin/calamares-logs-helper"); do [ "$f" = /var/log/casper.log ] || ls "$ROOT$f" 2>&1 >/dev/null; done)"
inside=$(chroot "$ROOT" lsinitramfs "/boot/$(ls "$ROOT/boot" | grep '^initrd.img-' | tail -1)" 2>/dev/null)
none "the start-up file can hand over to Windows" "$(for f in scripts/init-premount/vatayana-windows usr/bin/efibootmgr usr/libexec/vatayana/windows-beside; do echo "$inside" | grep -qx "$f" || echo "$f"; done)"
none "the start-up file has all it needs to open a disk, and no network drivers" "$(for part in nvme/host/nvme.ko ata/ahci.ko usb/storage/uas.ko usb/storage/usb-storage.ko pci/controller/vmd.ko md/dm-crypt.ko mmc/host/sdhci-pci.ko sbin/cryptsetup askpass \
    drivers/hid/usbhid/usbhid.ko watermark.png; do echo "$inside" | grep -q "$part" || grep -q "/$part" "$ROOT"/lib/modules/*/modules.builtin || echo "missing: $part"; done; echo "$inside" | grep -m3 'drivers/net/ethernet/.*\.ko')"
exit $bad
