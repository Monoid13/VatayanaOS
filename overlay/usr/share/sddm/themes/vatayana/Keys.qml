/* The on-screen keyboard. The system draws it; this says when it's there and how much room it takes. */
import QtQuick
import org.kde.plasma.workspace.keyboardlayout as Keyboards

Item {
    id: keyboard
    readonly property bool shown: Keyboards.KWinVirtualKeyboard.visible
    height: Qt.inputMethod.keyboardRectangle.height
    function show() {
        if (!settled) { asked = Date.now(); }
        Keyboards.KWinVirtualKeyboard.enabled = true;
        Keyboards.KWinVirtualKeyboard.active = true;
        Qt.inputMethod.show();
    }
    function putAway() { hide.stop(); again.stop(); if (shown) { Keyboards.KWinVirtualKeyboard.active = false; } }

    // The first time, it opens before it has been told that this is for a password, and starts with a capital
    // letter. Opened again, it knows. So this closes and opens it once.
    property bool settled: false
    property real asked: 0
    onShownChanged: { if (shown && !settled) { settled = true; hide.interval = Math.max(400, (Date.now() - asked) / 8); hide.start(); } }
    Timer { id: hide; onTriggered: { Keyboards.KWinVirtualKeyboard.active = false; again.start(); } }
    Timer { id: again; interval: 300; onTriggered: keyboard.show() }
}
