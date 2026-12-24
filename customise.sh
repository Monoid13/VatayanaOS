#!/bin/sh
# Runs *inside* the unpacked system (build.sh starts it there). Installs every
# available update, adds Vatayana's extra software, and tightens security.
set -eu
export DEBIAN_FRONTEND=noninteractive LC_ALL=C

# Ubuntu's main server carries the security updates too, so one server is enough here.
cat > /tmp/build-sources.list <<'SOURCES'
deb http://archive.ubuntu.com/ubuntu resolute main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu resolute-updates main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu resolute-security main restricted universe multiverse
SOURCES
apt() {
    apt-get -y -o Dir::Etc::SourceList=/tmp/build-sources.list -o Dir::Etc::SourceParts=/dev/null \
        -o Acquire::Retries=5 -o Acquire::http::Timeout=30 -o Dpkg::Use-Pty=0 -o Dpkg::Options::=--force-unsafe-io -o Dpkg::Options::=--force-confold "$@"
}

# Nothing should try to start while we're only preparing files.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 755 /usr/sbin/policy-rc.d

old_kernels=$(dpkg-query -W -f '${Package} ${db:Status-Status}\n' 'linux-image-[0-9]*' | awk '$2 == "installed" { print $1 }')

echo "-- Taking out games and other distractions"
apt-get -y -qq purge kpat kmines ksudoku kmahjongg neochat plasma-welcome \
    kdegames-card-data kdegames-mahjongg-data-kf6 libkdegames6-6 libkdegames6-i18n \
    kunifiedpush libkunifiedpush1 libkunifiedpush-data          # NeoChat's helper: nothing else uses it

echo "-- Installing updates"
dpkg --add-architecture i386          # many Windows programs are 32-bit
apt -o APT::Update::Error-Mode=any update -qq
apt dist-upgrade -qq

echo "-- Adding software"
# The list says what each one is for.
# shellcheck disable=SC2046
apt install -qq --no-install-recommends $(sed 's/#.*//' /usr/share/vatayana/packages)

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
EARLYOOM_ARGS="-r 3600 -m 4 -s 10 --avoid '^(plasmashell|kwin_wayland|Xwayland|sddm|sddm-helper|kded6|systemd|dbus-daemon|qemu-system-x86)$'"
OOM
/usr/libexec/vatayana/switch-on install

# New people start with their own first letter as a picture, not KDE's cogwheel.
rm -f /etc/skel/.face /etc/skel/.face.icon
rm -f /etc/skel/Desktop/org.kubuntu.web.home.desktop /etc/skel/Desktop/org.kfocus.web.howtos.desktop

echo "-- Golden folders, to go with the golden sea"
# Papirus has folders in many colours; "folder" is a shortcut to the blue one. Point it at yellow.
find /usr/share/icons/Papirus* -type l \( -lname 'folder-blue*' -o -lname 'user-blue*' \) | while read -r link; do
    yellow=$(readlink "$link" | sed 's/-blue/-yellow/')
    if [ -e "$(dirname "$link")/$yellow" ]; then ln -sf "$yellow" "$link"; fi
done
# These lists tell other programs than KDE's which icons there are. Without them, each looks through 100,000 files at every start.
for theme in /usr/share/icons/Papirus* /usr/share/icons/breeze /usr/share/icons/breeze-dark; do gtk-update-icon-cache -qf "$theme"; done

echo "-- Keeping LibreOffice from announcing what's new"
office=$(dpkg-query -W -f '${Version}' libreoffice-common | sed 's/^[0-9]*://; s/^\([0-9]*\.[0-9]*\).*/\1/')
sed -i "s|<prop oor:name=\"ooSetupLastVersion\" oor:op=\"fuse\"><value>[0-9.]*<|<prop oor:name=\"ooSetupLastVersion\" oor:op=\"fuse\"><value>$office<|" \
    /usr/lib/libreoffice/share/registry/vatayana.xcd

echo "-- The installer's software page"
# Kubuntu's "minimal" takes out LibreOffice, the app store's parts and phone connection, which Vatayana's own
# apps count on. Ours leaves out what nothing else needs. The words are inside the program: same length, or shorter.
page=/usr/lib/x86_64-linux-gnu/calamares/modules/pkgselect/libcalamares_viewmodule_pkgselect.so
modules=/etc/calamares/modules/pkgselect_context.conf
perl -0pi -e 's/Web browser, utilities, office software, games, and media players/Web browser, utilities, office software and media players\0\0\0\0\0\0\0\0/; s/Only the desktop environment/Without music and video apps/' "$page"
sed -i 's/--purge remove kmahjongg .*"$/--purge remove elisa haruna"/; /apt-get -y autoremove/d; s/--force-confnew/--force-confold/' "$modules"
if ! grep -q 'Without music and video apps' "$page" || ! grep -q 'remove elisa haruna"' "$modules" || grep -q 'confnew' "$modules"; then
    echo "The installer's software page has changed: look at it again." >&2; exit 1
fi

echo "-- Plain names for the everyday apps"
# "Files" says more than "Dolphin". These copies are found before the originals, so updates don't
# undo them. Searching for the old name still works.
mkdir -p /usr/local/share/applications
while IFS='|' read -r app name zh es fr de; do
    original=/usr/share/applications/$app.desktop
    [ -f "$original" ] || { echo "No $original to rename" >&2; exit 1; }
    old=$(sed -n 's/^Name=//p' "$original" | head -1)
    awk -v name="$name" -v old="$old" -v names="[zh_CN]=$zh|[es]=$es|[fr]=$fr|[de]=$de" '
        /^\[/ { main = ($0 == "[Desktop Entry]"); print; if (main) print "X-KDE-Keywords=" old; next }
        main && /^Name=/ { print "Name=" name; n = split(names, all, "|"); for (i = 1; i <= n; i++) print "Name" all[i]; next }
        main && /^Name\[(en|zh_CN|es|fr|de)/ { next }
        main && /^X-KDE-Keywords=/ { next }
        main && /^Keywords=/ { sub(/^Keywords=/, "Keywords=" old ";"); keywords = 1 }
        { print }' "$original" > "/usr/local/share/applications/$app.desktop"
done <<'NAMES'
org.kde.dolphin|Files|文件|Archivos|Fichiers|Dateien
org.kde.discover|App Store|应用商店|Tienda de aplicaciones|Boutique d'applications|App Store
systemsettings|Settings|设置|Configuración|Paramètres|Einstellungen
org.kde.kcalc|Calculator|计算器|Calculadora|Calculatrice|Rechner
org.kde.konsole|Terminal|终端|Terminal|Terminal|Terminal
org.kde.kwrite|Text Editor|文本编辑器|Editor de texto|Éditeur de texte|Texteditor
org.kde.gwenview|Photos|照片|Fotos|Photos|Fotos
org.kde.okular|PDF Reader|PDF 阅读器|Lector de PDF|Lecteur PDF|PDF-Reader
org.kde.spectacle|Snipping Tool|截图工具|Recortes|Outil Capture d'écran|Snipping Tool
org.kde.elisa|Music|音乐|Música|Musique|Musik
org.kde.haruna|Videos|视频|Vídeos|Vidéos|Videos
org.kde.ark|Zip Files|压缩文件|Archivos ZIP|Fichiers ZIP|ZIP-Dateien
org.kde.kdeconnect.app|Phone Connect|手机连接|Conectar el móvil|Connexion au téléphone|Handy verbinden
org.kde.partitionmanager|Disks|磁盘|Discos|Disques|Datenträger
timeshift-gtk|Restore Points|还原点|Puntos de restauración|Points de restauration|Wiederherstellungspunkte
org.kde.kclock|Clock|时钟|Reloj|Horloge|Uhr
org.kde.kamoso|Camera|相机|Cámara|Appareil photo|Kamera
org.kde.filelight|Disk Space|磁盘空间|Espacio en disco|Espace disque|Speicherplatz
org.kde.kcolorchooser|Colour Picker|取色器|Selector de color|Pipette à couleurs|Farbwähler
org.kde.kcharselect|Character Map|字符映射表|Mapa de caracteres|Table des caractères|Zeichentabelle
org.kde.kinfocenter|System Information|系统信息|Información del sistema|Informations système|Systeminformationen
org.kde.kwalletmanager|Saved Passwords|已保存的密码|Contraseñas guardadas|Mots de passe enregistrés|Gespeicherte Passwörter
org.kde.kdeconnect.sms|Text Messages|短信|Mensajes de texto|SMS|SMS
org.kde.skanpage|Scanner|扫描仪|Escáner|Scanner|Scanner
org.kde.qrca|QR Code Scanner|二维码扫描|Lector de códigos QR|Lecteur de QR codes|QR-Code-Scanner
org.kde.plasma.emojier|Emoji|表情符号|Emojis|Émojis|Emojis
org.remmina.Remmina|Remote Desktop|远程桌面|Escritorio remoto|Bureau à distance|Remotedesktop
NAMES
# Tools for experts and leftovers from Kubuntu. They still work, but don't crowd the Start menu.
while read -r app; do
    original=/usr/share/applications/$app.desktop
    [ -f "$original" ] || continue
    awk '/^NoDisplay=/ { next } { print } $0 == "[Desktop Entry]" { print "NoDisplay=true" }' "$original" > "/usr/local/share/applications/$app.desktop"
done <<'HIDDEN'
apport-kde
calamares
calamares-launch-oem
htop
im-config
info
kde_wacom_tabletfinder
org.fcitx.Fcitx5
org.kde.drkonqi.coredump.gui
org.kde.kate
org.kde.khelpcenter
org.kde.kmenuedit
org.kde.ksystemlog
org.kfocus.web.howtos
org.kubuntu.manage-software
org.kubuntu.restore-desktop-links
org.kubuntu.web.home
synaptic
vim
HIDDEN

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
