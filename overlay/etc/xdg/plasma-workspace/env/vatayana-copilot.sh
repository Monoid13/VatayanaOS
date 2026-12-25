# The Copilot key sends Windows+Shift+F23. Without this, F23 has a meaning that KDE has no name for, and the key can't be used.
# The second one is ours: see /etc/xkb. They add to what is set already. The sign-in screen doesn't read this file.
export XKB_DEFAULT_OPTIONS="${XKB_DEFAULT_OPTIONS:+$XKB_DEFAULT_OPTIONS,}fkeys:basic_13-24,vatayana:copilot"
