/* Whether Caps Lock is on. SDDM doesn't know this under Wayland. */
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator

KeyboardIndicator.KeyState { key: Qt.Key_CapsLock }
