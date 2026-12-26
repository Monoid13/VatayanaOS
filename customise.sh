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
apt-get -y -qq purge kcalc          # Vatayana has its own calculator

echo "-- Installing updates"
dpkg --add-architecture i386          # many Windows programs are 32-bit
apt -o APT::Update::Error-Mode=any update -qq
apt dist-upgrade -qq

echo "-- Adding software"
# The list says what each one is for.
# shellcheck disable=SC2046
apt install -qq --no-install-recommends $(sed 's/#.*//' /usr/share/vatayana/packages)

# What "Office on this computer" needs, so it has less to wait for. Docker stays off until someone sets that up:
# install-winapps-tools switches it on, and also installs all this where it's missing.
apt install -qq --no-install-recommends docker.io docker-compose-v2 freerdp3-x11 git netcat-openbsd libnotify-bin
systemctl disable -q docker.service docker.socket containerd.service

echo "-- Removing the old kernel"
newest=$(ls /boot/vmlinuz-* | sort -V | tail -1 | sed 's|/boot/vmlinuz-||')
for package in $old_kernels; do
    version=${package#linux-image-}
    [ "$version" = "$newest" ] && continue
    # Some of its parts have only the number in their name, without "-generic".
    apt purge -qq $(dpkg-query -W -f '${Package} ${db:Status-Status}\n' "linux-*-$version" "linux-*-${version%-*}" 2>/dev/null |
        awk '$2 == "installed" { print $1 }')
done

echo "-- Leaving out what nobody needs"
# Only from the ISO: a computer that already has Vatayana keeps them, because someone may be using them.
#   ibus-data                       words for the emoji window of another typing helper. Ours has its own
#   bpftrace ... sysstat            for people who work on the kernel. sysstat also measured the computer every ten minutes
#   plasma-distro-release-notifier  says when there's a new Ubuntu, which is switched off here. It brings 240 MB of tools for
#                                   programmers. An update that switches it on has to install this again
#   plocate                         lists all files on the disk every night, for one command in the terminal
#   plasma-workspace-wallpapers     thirty more. Ours, KDE's newest and Kubuntu's three stay
#   fonts-ibm-plex                  letters that nothing here uses
unneeded="ibus-data bpftrace bpfcc-tools linux-perf trace-cmd sysstat plasma-distro-release-notifier plocate plasma-workspace-wallpapers fonts-ibm-plex"
would_go() { apt -s "$@" | awk '$1 == "Purg" || $1 == "Remv" { print $2 }' | sort -u; }
# shellcheck disable=SC2086
others=$(would_go purge $unneeded | grep -vxF "$(echo "$unneeded" | tr ' ' '\n')" || true)
if [ -n "$others" ]; then echo "Something else needs what's left out:" $others >&2; exit 1; fi
loose=$(would_go autoremove)
# shellcheck disable=SC2086
apt purge -qq $unneeded
# What only these needed goes with them.
left=$(would_go autoremove | grep -vxF "${loose:-none}" || true)
# shellcheck disable=SC2086
if [ -n "$left" ]; then apt purge -qq $left; fi

echo "-- Tightening security"
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf        # firewall on: nothing gets in uninvited
# This service listens to the whole network for printers and has had serious
# holes. Modern printers are found without it.
systemctl disable -q cups-browsed.service && systemctl mask -q cups-browsed.service
# These only cost time at each start: a second copy of the system's diary, settings for sensors that nobody made,
# and tidying up after disk checks that this system doesn't do.
systemctl disable -q rsyslog.service lm-sensors.service e2scrub_reap.service && mkdir -p /var/lib/vatayana && touch /var/lib/vatayana/quicker-start
# rsyslog made this file. The installer copies it as its very last step, and without it says that the installation failed.
install -m 640 -o syslog -g adm /dev/null /var/log/syslog

echo "-- Keeping it running and up to date"
# Never close the desktop itself, only the app that's using the memory. memory-full then tells its owner.
cat > /etc/default/earlyoom <<'OOM'
EARLYOOM_ARGS="-r 3600 -m 4 -s 10 -P /usr/libexec/vatayana/memory-full --avoid '^(plasmashell|kwin_wayland|Xwayland|sddm|sddm-helper|kded6|systemd|dbus-daemon|qemu-system-x86)$'"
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
# The tick box for a tool to run virtual machines (it's in the App Store) becomes the one for Windows and Office. Without
# the tick, Word and the others don't show anywhere: a step before takes them away, and the tick brings them back. It has to be
# this way round, because the installer forgets a box that isn't ticked. With it, Welcome offers to set Windows up after the first sign-in.
perl -0pi -e 'sub same { my ($new, $old) = @_; $new . "\0" x (length($old) - length($new)) }
    s/(Virtual Machine Manager)/same("Windows and Office", $1)/e;
    s/(Desktop user interface for managing virtual machines through libvirt)/same("Word, Excel, Outlook and more. Needs your own Windows and Office", $1)/e' "$page"
perl -0pi -e 's/("packages\.virtmanagerButton":\n).*?(?=^"|\z)/$1    true: "\/usr\/libexec\/vatayana\/office-apps ticked"\n/ms' "$modules"
before=/etc/calamares/modules/shellprocess_add386arch.conf
echo '    - command: "/usr/libexec/vatayana/office-apps not-ticked"' >> "$before"
sed -i 's/--purge remove kmahjongg .*"$/--purge remove elisa haruna"/; /apt-get -y autoremove/d; s/--force-confnew/--force-confold/' "$modules"
if ! grep -q 'Without music and video apps' "$page" || ! grep -q 'remove elisa haruna"' "$modules" || grep -q 'confnew' "$modules" ||
    ! grep -q 'Windows and Office' "$page" || ! grep -q 'office-apps ticked' "$modules" || ! sed -n '/^script:$/,$p' "$before" | grep -q 'office-apps not-ticked' || grep -q 'virt-manager' "$modules"; then
    echo "The installer's software page has changed: look at it again." >&2; exit 1
fi

# Ubuntu's copy of the installer reads this setting the wrong way round: with "false" it only warns, and lets someone
# finish without any password. If they put that right one day, "true" asks for a good password just the same.
users=/etc/calamares/modules/users.conf
# The one rule is 8 characters. The other checker's "too weak" doesn't say what's wrong, and would stop people now.
sed -i 's/^allowWeakPasswordsDefault: false$/allowWeakPasswordsDefault: true/; /^    libpwquality:$/,/^[^ ]/{/^ /d}' "$users"

echo "-- Plain names for the everyday apps"
/usr/libexec/vatayana/plain-names install

# Two readers with known holes that Ubuntu doesn't mend for everybody. The picture kind EXR is for film studios, but any file
# called .jpg reaches its reader, and Files makes a preview without a click. The other is for faxes. "Diverted" stays so after updates.
mkdir -p /usr/lib/vatayana-off                      # not beside the others: Qt loads them there under any name
for part in qt6/plugins/imageformats/kimg_exr.so qt6/plugins/kf6/thumbcreator/exrthumbnail.so qt6/plugins/okular_generators/okularGenerator_fax.so; do
    [ -e "/usr/lib/x86_64-linux-gnu/$part" ]            # moved? Then this must be looked at again
    dpkg-divert --quiet --local --rename --divert "/usr/lib/vatayana-off/${part##*/}" --add "/usr/lib/x86_64-linux-gnu/$part"
done
dpkg-divert --quiet --local --rename --divert /usr/lib/vatayana-off/okularApplication_fax.desktop --add /usr/share/applications/okularApplication_fax.desktop
# Text Editor is built on Kate, so that has to stay. Its Projects run programs that a hidden folder beside a file asks for,
# and one double-click on a prepared shortcut is enough. Kate from the App Store has them.
projects=qt6/plugins/kf6/ktexteditor/kateprojectplugin.so
[ -e "/usr/lib/x86_64-linux-gnu/$projects" ]
dpkg-divert --quiet --local --rename --divert /usr/lib/vatayana-off/kateprojectplugin.so --add "/usr/lib/x86_64-linux-gnu/$projects"
# Word and the others: the installer takes them away again if nobody ticks Windows and Office.
/usr/libexec/vatayana/office-apps ticked
mkdir -p /var/lib/vatayana && touch /var/lib/vatayana/office-apps

echo "-- Sparing new accounts KDE's converters for old settings"
# They're about 20 programs, all run at the first sign-in, and a new account has nothing old to convert. Whatever KDE
# adds later still runs. The ones for GTK do stay: they also write the first settings for GTK apps.
for file in /usr/share/kconf_update/*.upd; do
    name=$(basename "$file")
    if [ "$name" != gtkconfig.upd ]; then
        printf '[%s]\ndone=%s\n\n' "$name" "$(sed -n 's/^Id=//p' "$file" | paste -sd,)"
    fi
done > /etc/skel/.config/kconf_updaterc

# Firefox and Thunderbird come with pictures of their own. These entries are found first and use Vatayana's; they hide
# themselves if the program is removed.
for app in firefox thunderbird; do
    entry=/var/lib/snapd/desktop/applications/${app}_$app.desktop
    [ ! -e "$entry" ] || sed "s|^Icon=/snap/.*|Icon=$app|; s|^Type=Application\$|&\nTryExec=/snap/bin/$app|" "$entry" > "/usr/share/applications/${app}_$app.desktop"
done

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

echo "-- Working out the rules that keep apps apart, so the first start doesn't have to"
python3 -I /tmp/ready-rules.py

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
