#!/bin/sh
# Disposable containers. No network during tests and no writes to the checkout.
set -eu
cd "$(dirname "$0")/.."
docker build -t vatayana-builder:test .
docker build -t vatayana-test:26.04 -f tools/Dockerfile.test .
run() {
    image=$1; shift
    docker run --rm -i --network none "$@" -v "$PWD:/vatayana:ro" -w /vatayana "$image" sh -eu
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
# Sign with a key that's thrown away. A copy of the project trusts it, because signing checks that the two halves fit.
mkdir /tmp/project
cp -r overlay tools /tmp/project
ssh-keygen -q -t ed25519 -N '' -f /tmp/key
echo "vatayana $(cat /tmp/key.pub)" > /tmp/project/overlay/usr/share/vatayana/update-key.pub
cd /tmp/project
cp /usr/lib/os-release /tmp/root/usr/lib/os-release
tools/make-update.py pack /tmp/root /tmp/update
if tools/make-release.sh /tmp/sample.iso /tmp/update /tmp/unsigned; then exit 1; fi
test ! -e /tmp/unsigned
ssh-keygen -q -t ed25519 -N '' -f /tmp/stranger
if UPDATE_SIGNING_KEY=$(cat /tmp/stranger) tools/make-update.py sign /tmp/update; then exit 1; fi
UPDATE_SIGNING_KEY=$(cat /tmp/key) tools/make-update.py sign /tmp/update
for damage in signature description archive missing extra; do
    bad=/tmp/bad-$damage
    cp -r /tmp/update "$bad"
    case $damage in
        signature) set -- "$bad"/*.sig; echo invalid > "$1" ;;
        description) set -- "$bad"/*.json; echo ' ' >> "$1" ;;
        archive) set -- "$bad"/*.tar.xz; echo damaged >> "$1" ;;
        missing) mv "$bad"/*.tar.xz /tmp/absent.tar.xz ;;
        extra) touch "$bad/vatayana-update-old.tar.xz" ;;
    esac
    if tools/make-release.sh /tmp/sample.iso "$bad" /tmp/rejected; then exit 1; fi
    test ! -e /tmp/rejected
done
echo "Verified that only a signed update is released, and only with the right key"
tools/make-release.sh /tmp/sample.iso /tmp/update /tmp/release
file=/tmp/release/vatayana-$(cat overlay/usr/share/vatayana/version).iso
join=/tmp/release/join-on-linux-or-mac.sh
sh "$join"
(cd /tmp/release && sha256sum -c SHA256SUMS)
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
python3 tools/test-office.py -v
python3 tools/test-dual-boot.py -v
python3 tools/test-everyday.py -v
python3 tools/test-app-store.py -v
python3 tools/test-waiting.py -v
python3 tools/test-background.py -v
python3 tools/test-colours.py -v
python3 tools/test-notes.py -v
python3 tools/test-calculator.py -v
python3 tools/test-algebra.py -v
python3 tools/test-steps.py -v
python3 tools/test-questions.py -v
python3 tools/test-subjects.py -v
python3 tools/test-graph.py -v
python3 tools/test-space.py -v
for file in po/*.po; do msgfmt -o /dev/null --check-format "$file"; done
desktop-file-validate overlay/usr/share/applications/*.desktop overlay/usr/share/vatayana/office/*.desktop overlay/etc/xdg/autostart/*.desktop
find overlay -name '*.qml' -print > /tmp/qml
while read -r file; do /usr/lib/qt6/bin/qmlformat "$file" >/dev/null; done < /tmp/qml
shellcheck -S error build.sh customise.sh tools/*.sh $(grep -rl '^#!/bin/sh' overlay)
apt-get -s --no-install-recommends install $(sed 's/#.*//' overlay/usr/share/vatayana/packages) >/tmp/packages
grep 'newly installed' /tmp/packages
SYSTEM

# Its own container: it replaces the package sources by pretend ones.
run vatayana-test:26.04 <<'LANGUAGES'
export LC_ALL=C.UTF-8
python3 tools/test-languages.py -v
LANGUAGES

# Their own container: they make a person, and pretend disks. Without --privileged they couldn't use those, and would skip most tests.
run vatayana-test:26.04 --privileged <<'SAFE'
export LC_ALL=C.UTF-8
tar -C overlay --mode='u+rwX,go+rX,go-w' -cf /tmp/overlay.tar usr/share/vatayana etc/xdg
tar -C / --no-overwrite-dir -xpf /tmp/overlay.tar
python3 tools/test-encryption.py -v
python3 tools/test-light.py -v
python3 tools/test-backup.py -v
python3 tools/test-from-windows.py -v
python3 tools/test-odd-input.py -v
python3 tools/test-teach.py -v
python3 tools/test-crash.py -v
python3 tools/test-full.py -v
python3 tools/test-email.py -v
python3 tools/test-snap.py -v
SAFE

run vatayana-test:26.04 <<'DESKTOP'
export LC_ALL=C.UTF-8 QT_QPA_PLATFORM=offscreen
cp -r overlay /tmp/tree
tools/translate.py install /tmp/tree
tar -C /tmp/tree --mode='u+rwX,go+rX,go-w' -cf /tmp/desktop.tar usr
tar -C / --no-overwrite-dir -xpf /tmp/desktop.tar
# The folders with an addition to one of systemd's own services are checked through that service.
systemd-analyze verify --man=no $(find overlay/usr/lib/systemd/system -maxdepth 1 -type f) systemd-sysctl.service systemd-hwdb-update.service
install -m 644 tools/test-desktop.py /tmp/test-desktop.py
cd /tmp
for lang in en de es fr zh_CN; do
    LANGUAGE=$lang runuser -u ubuntu -- python3 -u /tmp/test-desktop.py
done
DESKTOP

run vatayana-test:26.04 --privileged <<'OFFICE'
# Setting it up doesn't let anyone use Docker, and it's only for one administrator.
for program in /usr/bin/apt-get /usr/bin/systemctl /usr/sbin/modprobe /usr/bin/docker; do ln -sf /usr/bin/true "$program"; done
groupadd -f docker
useradd -G sudo ann
useradd ben
useradd -G sudo,docker cas
useradd -G sudo,docker dan
may() { id -nG "$1" | tr ' ' '\n' | grep -qx docker; }
as() { PKEXEC_UID=$(id -u "$1") "overlay/usr/libexec/vatayana/$2"; }
owner=/var/lib/vatayana-office/owner
if as ben install-winapps-tools; then exit 1; fi
test ! -e "$owner"
as ann install-winapps-tools
as ann install-winapps-tools
if may ann; then exit 1; fi
if as cas install-winapps-tools; then exit 1; fi
[ "$(cat "$owner")" = "$(id -u ann)" ]
echo secret > /var/lib/vatayana-office/wishes.json
userdel ann                 # its Windows isn't handed on to someone else
as cas install-winapps-tools
[ "$(cat "$owner")" = "$(id -u cas)" ]
test ! -e /var/lib/vatayana-office/wishes.json
# Vatayana 2.0 did let people use Docker. An update takes it back, but only where it gave it.
mkdir /var/lib/vatayana-docker
touch /var/lib/vatayana-docker/dan /var/lib/vatayana-docker/gone
sed -n '/^for file in .*vatayana-docker/,/^done/p' overlay/usr/libexec/vatayana/after-update > /tmp/take-back
grep -q gpasswd /tmp/take-back
sh -eu /tmp/take-back
if may dan; then exit 1; fi
may cas
[ -z "$(ls /var/lib/vatayana-docker)" ]
echo 'Nobody gets to use Docker, and older access is taken back'
python3 tools/test-office-box.py -v
OFFICE

run vatayana-test:26.04 <<'UPDATER'
export VATAYANA_ROOT=/tmp/base
mkdir /tmp/update /etc/vatayana
echo file:///tmp/update > /etc/vatayana/update-source
cp -r overlay /tmp/base
cp -r overlay /tmp/new
cp /usr/lib/os-release /tmp/new/usr/lib/os-release
echo 0 > /tmp/base/usr/share/vatayana/version
echo before >/tmp/base/usr/bin/vatayana-manual
# Both sides trust a key that's made here and thrown away.
mkdir /tmp/project
cp -r overlay tools /tmp/project
ssh-keygen -q -t ed25519 -N '' -f /tmp/key
for place in base new project/overlay; do
    echo "vatayana $(cat /tmp/key.pub)" > "/tmp/$place/usr/share/vatayana/update-key.pub"
done
tools/make-update.py list /tmp/base
tools/make-update.py list /tmp/new
tools/make-update.py pack /tmp/new /tmp/update
if overlay/usr/bin/vatayana-update; then exit 1; fi
UPDATE_SIGNING_KEY=$(cat /tmp/key) /tmp/project/tools/make-update.py sign /tmp/update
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
test -z "$($up --check)"
"$up" | grep "went back from version $version"
test "$(cat /tmp/base/usr/bin/vatayana-manual)" = before
set -- /tmp/update/*.tar.xz
echo broken >> "$1"
if "$up" --again; then exit 1; fi
test "$(cat /tmp/base/usr/bin/vatayana-manual)" = before
sed -i "s/$version/$version.1/" /tmp/update/*.json
if "$up"; then exit 1; fi
test "$(cat /tmp/base/usr/bin/vatayana-manual)" = before
echo 'Rollback, and rejection of unsigned, damaged and altered updates verified'
UPDATER
echo "Docker tests passed"
