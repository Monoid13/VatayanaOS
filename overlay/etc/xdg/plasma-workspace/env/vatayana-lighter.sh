# Lighter settings for computers that need them. They come before KDE's defaults and after everything a person has chosen
# in Settings, and nothing is written down: with more memory, they're gone at the next sign-in.
vatayana_light=
# Less than about 5 GB of memory
while read -r vatayana_name vatayana_size _; do
    if [ "$vatayana_name" = MemTotal: ]; then
        if [ "$vatayana_size" -lt 5000000 ]; then vatayana_light=effects; fi
        break
    fi
done < /proc/meminfo
# No graphics card that can draw for us
for vatayana_name in /dev/dri/renderD*; do
    [ -e "$vatayana_name" ] || vatayana_light="$vatayana_light still"
done
for vatayana_name in $vatayana_light; do
    XDG_CONFIG_DIRS=/usr/share/vatayana/lighter/$vatayana_name:${XDG_CONFIG_DIRS:-/etc/xdg}
    export XDG_CONFIG_DIRS
done
# There, one picture can take over 0.1 seconds. Qt then takes the window for hidden, sees that it isn't, and draws everything
# again: the desktop could stay black for ten minutes. Only there: elsewhere, it would hold up a window that's really hidden.
case $vatayana_light in *still*)
    export QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000 ;;
esac
unset vatayana_light vatayana_name vatayana_size
