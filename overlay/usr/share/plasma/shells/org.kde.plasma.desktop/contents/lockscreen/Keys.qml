/* The on-screen keyboard. The system draws it; this says when it's there and how much room it takes. */
import QtQuick
import org.kde.plasma.workspace.keyboardlayout as Keyboards

Item {
    id: keyboard
    readonly property bool shown: Keyboards.KWinVirtualKeyboard.visible
    height: Qt.inputMethod.keyboardRectangle.height
    function show() {
        if (!settled) { asked = Date.now(); }
        if (!used) { used = true; before = Keyboards.KWinVirtualKeyboard.enabled; }
        Keyboards.KWinVirtualKeyboard.enabled = true;
        Keyboards.KWinVirtualKeyboard.active = true;
        Qt.inputMethod.show();
    }
    // Leaves it switched on or off, as it was: the desktop behind the lock screen shares this setting.
    function putAway() {
        hide.stop(); again.stop();
        if (used) { used = false; Keyboards.KWinVirtualKeyboard.enabled = before; }
        if (shown) { Keyboards.KWinVirtualKeyboard.active = false; }
    }
    property bool allowed: true         // the lock screen says no while it shows the time
    property bool used: false
    property bool before: false

    // The first time, it opens before it has been told that this is for a password, and starts with a capital
    // letter. Opened again, it knows. So this closes and opens it once.
    property bool settled: false
    property real asked: 0
    onShownChanged: { if (shown && !allowed) { putAway(); } else if (shown && !settled) { settled = true; hide.interval = Math.max(400, (Date.now() - asked) / 8); hide.start(); } }
    Timer { id: hide; onTriggered: { Keyboards.KWinVirtualKeyboard.active = false; again.start(); } }
    Timer { id: again; interval: 300; onTriggered: keyboard.show() }
}
