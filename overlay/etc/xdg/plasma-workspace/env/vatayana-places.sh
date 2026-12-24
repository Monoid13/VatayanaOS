# In English, the list beside your files says "Recycle Bin", as the desktop does, and is in the order
# you know from Windows. KDE's translations already use Windows' word in other languages.
case ${LC_ALL:-${LC_MESSAGES:-${LANG:-}}} in en*)
    places="${XDG_DATA_HOME:-$HOME/.local/share}/user-places.xbel"
    if [ -e "$places" ]; then
        sed -i 's|<title>Trash</title>|<title>Recycle Bin</title>|' "$places"
    else
        mkdir -p "${places%/*}"
        sed "s|@HOME@|$HOME|" /usr/share/vatayana/places.xbel > "$places"
    fi
esac
