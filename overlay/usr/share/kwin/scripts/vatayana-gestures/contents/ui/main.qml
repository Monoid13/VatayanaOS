/* Three fingers on a touchpad, as on Windows: up shows all windows, down closes that or shows the desktop. */
import QtQuick
import org.kde.kwin

Item {
    id: swipes

    property bool up: false

    function swiped(upwards) {
        // With desktops above each other, KWin itself uses these swipes to go between them.
        if (Workspace.desktopGridHeight > 1) return;
        up = upwards;
        if (!Workspace.isEffectActive("overview")) desktopShown.call();
        else if (!up) allWindows.call();
    }

    SwipeGestureHandler {
        direction: SwipeGestureHandler.Direction.Up
        onActivated: swipes.swiped(true)
    }
    SwipeGestureHandler {
        direction: SwipeGestureHandler.Direction.Down
        onActivated: swipes.swiped(false)
    }
    DBusCall {      // a script can only learn this by asking. From the desktop, up first brings the windows back
        id: desktopShown
        service: "org.kde.KWin"; path: "/KWin"; dbusInterface: "org.freedesktop.DBus.Properties"; method: "Get"
        arguments: ["org.kde.KWin", "showingDesktop"]
        onFinished: values => { if (values[0] === swipes.up) Workspace.slotToggleShowDesktop(); else if (swipes.up) allWindows.call(); }
    }
    DBusCall {      // the same as Windows+Tab
        id: allWindows
        service: "org.kde.kglobalaccel"; path: "/component/kwin"; dbusInterface: "org.kde.kglobalaccel.Component"
        method: "invokeShortcut"; arguments: ["Overview"]
    }
}
