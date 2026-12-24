#!/bin/sh
# Disposable containers. No network during tests and no writes to the checkout.
set -eu
cd "$(dirname "$0")/.."
docker build -t vatayana-builder:test .
docker build -t vatayana-test:26.04 -f tools/Dockerfile.test .
run() {
    docker run --rm -i --network none -v "$PWD:/vatayana:ro" -w /vatayana "$1" sh -eu
}

run vatayana-builder:test <<'BUILDER'
python3 tools/test-update.py -v
python3 tools/translate.py check
cp -r overlay /tmp/root
tools/translate.py install /tmp/root
tools/make-update.py list /tmp/root
cd /tmp
mksquashfs root filesystem.squashfs -processors 2 -comp zstd -Xcompression-level 12 -b 262144 -noappend -quiet -no-progress
xorriso -outdev sample.iso -map filesystem.squashfs /casper/filesystem.squashfs
xorriso -osirrox on -indev sample.iso -extract /casper/filesystem.squashfs restored
cmp filesystem.squashfs restored
unsquashfs -processors 2 -q -n -d extracted restored
cd extracted
sha256sum --quiet -c usr/share/vatayana/manifest
echo "Verified $(wc -l < usr/share/vatayana/manifest) files after ISO extraction"
cd /vatayana
mkdir /tmp/update
echo sample > /tmp/update/vatayana-update-test
tools/make-release.sh /tmp/sample.iso /tmp/update /tmp/release
file=/tmp/release/vatayana-$(cat overlay/usr/share/vatayana/version).iso
join=/tmp/release/join-on-linux-or-mac.sh
sh "$join"
cmp /tmp/sample.iso "$file"
echo damaged >> "$file.part1"
if sh "$join"; then exit 1; fi
cmp /tmp/sample.iso "$file"
mv "$file" /tmp/good.iso
if sh "$join"; then exit 1; fi
test ! -e "$file"
echo "Verified release joining and protection of existing ISOs"
BUILDER

run vatayana-test:26.04 <<'SYSTEM'
export LC_ALL=C.UTF-8
python3 tools/test-update.py -v
python3 tools/test-files.py
for file in po/*.po; do msgfmt -o /dev/null --check-format "$file"; done
desktop-file-validate overlay/usr/share/applications/*.desktop overlay/etc/xdg/autostart/*.desktop
find overlay -name '*.qml' -print > /tmp/qml
while read -r file; do /usr/lib/qt6/bin/qmlformat "$file" >/dev/null; done < /tmp/qml
shellcheck -S error build.sh customise.sh tools/*.sh $(grep -rl '^#!/bin/sh' overlay)
apt-get -s --no-install-recommends install $(sed 's/#.*//' overlay/usr/share/vatayana/packages) >/tmp/packages
grep 'newly installed' /tmp/packages
SYSTEM

run vatayana-test:26.04 <<'DESKTOP'
export LC_ALL=C.UTF-8 QT_QPA_PLATFORM=offscreen
cp -r overlay /tmp/tree
tools/translate.py install /tmp/tree
tar -C /tmp/tree --mode='u+rwX,go+rX,go-w' -cf /tmp/desktop.tar usr
tar -C / --no-overwrite-dir -xpf /tmp/desktop.tar
systemd-analyze verify --man=no overlay/usr/lib/systemd/system/*
install -m 644 tools/test-desktop.py /tmp/test-desktop.py
cd /tmp
for lang in en de es fr zh_CN; do
    LANGUAGE=$lang runuser -u ubuntu -- python3 -u /tmp/test-desktop.py
done
DESKTOP

run vatayana-test:26.04 <<'UPDATER'
export VATAYANA_ROOT=/tmp/base
mkdir /tmp/update /etc/vatayana
echo file:///tmp/update > /etc/vatayana/update-source
cp -r overlay /tmp/base
cp -r overlay /tmp/new
cp /usr/lib/os-release /tmp/new/usr/lib/os-release
echo 0 > /tmp/base/usr/share/vatayana/version
echo before >/tmp/base/usr/bin/vatayana-manual
tools/make-update.py list /tmp/base
tools/make-update.py list /tmp/new
tools/make-update.py pack /tmp/new /tmp/update
echo custom >/tmp/base/etc/xdg/kdeglobals
version=$(cat overlay/usr/share/vatayana/version)
up=overlay/usr/bin/vatayana-update
test "$($up --check)" = "$version"
pids=''
for n in $(seq 1 12); do "$up" > /tmp/log.$n & pids="$pids $!"; done
for p in $pids; do wait "$p"; done
test "$(grep -l '^Updating ' /tmp/log.* | wc -l)" = 1
test "$(grep -l 'up to date' /tmp/log.* | wc -l)" = 11
cmp /tmp/new/usr/bin/vatayana-manual /tmp/base/usr/bin/vatayana-manual
test "$(cat /tmp/base/etc/xdg/kdeglobals)" = custom
test -z "$($up --check)"
echo '12 simultaneous update processes serialized'
"$up" --undo
test "$(cat /tmp/base/usr/bin/vatayana-manual)" = before
test "$(cat /tmp/base/etc/xdg/kdeglobals)" = custom
test "$($up --check)" = "$version"
set -- /tmp/update/*.tar.xz
echo broken >> "$1"
if "$up" ; then exit 1; fi
test "$(cat /tmp/base/usr/bin/vatayana-manual)" = before
echo 'Rollback and checksum rejection verified'
UPDATER
echo "Docker tests passed"
