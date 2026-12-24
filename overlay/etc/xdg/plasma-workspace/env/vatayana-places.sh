# In English, the list beside your files says "Recycle Bin", as the desktop does, and is in the order
# you know from Windows. KDE's translations already use Windows' word in other languages.
# A language chosen in Settings comes first. KDE hasn't read it yet when this runs.
places="${XDG_DATA_HOME:-$HOME/.local/share}/user-places.xbel"
language=$(kreadconfig6 --file plasma-localerc --group Translations --key LANGUAGE)
[ -n "$language" ] || language=${LANGUAGE:-$(kreadconfig6 --file plasma-localerc --group Formats --key LANG)}
case ${language:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}} in
    en*)
        if [ -s "$places" ]; then
            sed -i 's|<title>Trash</title>|<title>Recycle Bin</title>|' "$places"
        else
            mkdir -p "${places%/*}"
            sed "s|@HOME@|$HOME|" /usr/share/vatayana/places.xbel > "$places"
        fi ;;
    *)  # KDE can only translate its own word
        if [ -s "$places" ]; then sed -i 's|<title>Recycle Bin</title>|<title>Trash</title>|' "$places"; fi ;;
esac
