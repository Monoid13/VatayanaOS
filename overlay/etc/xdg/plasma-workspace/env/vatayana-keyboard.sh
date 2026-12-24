# KDE only lets the on-screen keyboard appear for a touchscreen, so with a mouse the button for it
# would do nothing. Without a touchscreen: allow it, but keep it off until it's asked for.
# With one, it comes up by itself when you tap somewhere to type.
if grep -qs '^E:ID_INPUT_TOUCHSCREEN=1' /run/udev/data/c13:*; then
    kwriteconfig6 --file kwinrc --group Wayland --key VirtualKeyboardEnabled --delete
else
    export KWIN_IM_SHOW_ALWAYS=1
    kwriteconfig6 --file kwinrc --group Wayland --key VirtualKeyboardEnabled false
fi
