/* The on-screen keyboard. The system draws it; this says when it's there and how much room it takes. */
import QtQuick
import org.kde.plasma.workspace.keyboardlayout as Keyboards

Item {
    readonly property bool shown: Keyboards.KWinVirtualKeyboard.visible
    height: Qt.inputMethod.keyboardRectangle.height
    function show() {
        Keyboards.KWinVirtualKeyboard.enabled = true;
        Keyboards.KWinVirtualKeyboard.active = true;
        Qt.inputMethod.show();
    }
}
