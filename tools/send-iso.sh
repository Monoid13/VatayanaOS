#!/bin/sh
# Puts a released ISO on the Internet Archive as one file, because GitHub's limit is 2 GB per file. The download button on
# the website leads there, always to the newest: https://archive.org/download/vatayanaos/vatayana.iso
#
#   tools/send-iso.sh <version> <empty folder>      needs about 8 GB there
#
# IA_ACCESS_KEY and IA_SECRET_KEY are the two keys from https://archive.org/account/s3.php. ".github/workflows/one-file.yml" runs it.
set -eu
version=$1; cd "$2"
releases=${RELEASES:-https://github.com/Monoid13/VatayanaOS/releases/download}
store=${STORE:-https://s3.us.archive.org}
shelf=${SHELF:-https://archive.org}
item=vatayanaos; file=vatayana.iso; pause=${PAUSE:-60}

echo "$version" | grep -qE '^[0-9]+(\.[0-9]+){0,3}$' || { echo "The version must be a number like 2.1." >&2; exit 1; }
[ -n "${IA_ACCESS_KEY:-}" ] && [ -n "${IA_SECRET_KEY:-}" ] || { echo "The secrets IA_ACCESS_KEY and IA_SECRET_KEY aren't there. They come from https://archive.org/account/s3.php" >&2; exit 1; }

get() { curl -sSfL --retry 5 --retry-delay 5 -o "$2" "$1"; }
get "$releases/v$version/SHA256SUMS" sums
: > $file
for part in $(grep -oE "vatayana-$version\.iso\.part[0-9]+$" sums | sort -V); do
    get "$releases/v$version/$part" part
    [ "$(sha256sum < part | cut -d' ' -f1)" = "$(grep " $part\$" sums | cut -d' ' -f1)" ] || { echo "$part arrived damaged." >&2; exit 1; }
    cat part >> $file
    rm part
done
whole=$(sha256sum < $file | cut -d' ' -f1)
grep -qx "$whole  vatayana-$version.iso" sums || { echo "The joined file isn't the released one." >&2; exit 1; }
echo "$whole  $file" > $file.sha256
echo "Joined version $version: $(stat -c %s $file) bytes, SHA-256 $whole"

there() { curl -sSfL "$shelf/metadata/$item/files" 2>/dev/null | python3 -I -c '
import json, sys
try: files = json.load(sys.stdin).get("result") or []
except ValueError: files = []
print(next((f.get("sha1", "") for f in files if f.get("name") == sys.argv[1]), ""))' "$1"; }

keys=$(mktemp); trap 'rm -f "$keys"' EXIT        # not on the command line, where other programs could read them
printf 'authorization: LOW %s:%s\n' "$IA_ACCESS_KEY" "$IA_SECRET_KEY" > "$keys"
send() {
    to=$store/$item/$1
    for try in 1 2 3 4 5 6; do
        said=$(curl -sS -o answer -w '%{http_code} %{redirect_url}' -T "$1" -H "@$keys" -H "x-archive-auto-make-bucket: 1" -H "x-archive-queue-derive: 0" \
            -H "x-archive-size-hint: $(stat -c %s "$1")" -H "Content-MD5: $(openssl md5 -binary "$1" | base64)" \
            -H "x-archive-meta-mediatype: software" -H "x-archive-meta-collection: open_source_software" -H "x-archive-meta-title: VatayanaOS" \
            -H "x-archive-meta-description: A Linux desktop built on Kubuntu that feels familiar to Windows users. Source and help: https://github.com/Monoid13/VatayanaOS" "$to") || said="000 "
        case $said in
            200\ *) return 0 ;;
            # It may name another of its own computers. The keys go nowhere else.
            30?\ https://*) at=${said#* }; host=${at#https://}; host=${host%%/*}
                case $host in *[!a-z0-9.-]*) at= ;; *.archive.org) ;; *) at= ;; esac
                [ -n "$at" ] || { echo "It wanted to send the file somewhere strange: $host" >&2; return 1; }
                to=$at; continue ;;
            401\ *|403\ *) echo "The Internet Archive refused: $(head -c 400 answer)" >&2; return 1 ;;
        esac
        echo "Try $try: $said $(head -c 300 answer 2>/dev/null)" >&2
        sleep "$pause"
    done
    return 1
}

for f in $file $file.sha256; do
    want=$(sha1sum < $f | cut -d' ' -f1)
    if [ "$(there $f)" = "$want" ]; then echo "$f is there already."; continue; fi
    send $f || { echo "$f couldn't be sent. Run this again later." >&2; exit 1; }
    echo "$f was sent."
done

# It takes a while until a file shows up. Then its checksum must be the same.
for f in $file $file.sha256; do
    want=$(sha1sum < $f | cut -d' ' -f1); n=0
    until [ "$(there $f)" = "$want" ]; do
        n=$((n + 1)); [ $n -lt 60 ] || { echo "$f was sent, but doesn't show up yet, or differs. Look at $shelf/details/$item" >&2; exit 1; }
        sleep "$pause"
    done
done
echo "Done: $shelf/download/$item/$file is version $version."
