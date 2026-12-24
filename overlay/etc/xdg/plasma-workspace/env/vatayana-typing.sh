# Chinese and other languages that need more than keys are typed with Fcitx. KDE runs one helper for typing,
# so for them it's Fcitx, and vatayana-keyboard swaps the on-screen keyboard in while it's shown.
# (Its own file, and read after vatayana-keyboard.sh, because the sign-in screen uses only that one.)
# KDE hasn't set the language chosen in Settings yet at this point, so ask for it.
vatayana_language=$(kreadconfig6 --file plasma-localerc --group Translations --key LANGUAGE)
[ -n "$vatayana_language" ] || vatayana_language=$(kreadconfig6 --file plasma-localerc --group Formats --key LANG)
case "${vatayana_language:-${LANG:-}}:$(ls "${XDG_CONFIG_HOME:-$HOME/.config}/fcitx5/profile" 2>/dev/null)" in
    zh*|*profile)
        kwriteconfig6 --file kwinrc --group Wayland --key InputMethod /usr/share/applications/fcitx5-wayland-launcher.desktop
        kwriteconfig6 --file kwinrc --group Wayland --key VirtualKeyboardEnabled true
        export XMODIFIERS=@im=fcitx ;;      # for older apps and Windows programs
    *)  kwriteconfig6 --file kwinrc --group Wayland --key InputMethod --delete ;;
esac
unset vatayana_language
rm -f "${XDG_RUNTIME_DIR:-/tmp}/vatayana-keyboard-borrowed"      # see vatayana-keyboard
