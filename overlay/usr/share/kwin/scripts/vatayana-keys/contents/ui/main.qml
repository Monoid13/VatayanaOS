/* Keys known from Windows that KWin has no action for, or one that does something else. */
import QtQuick
import org.kde.kwin

Item {
    id: keys

    property var tucked: []         // what Windows+Home minimised

    function usable() {
        const w = Workspace.activeWindow;
        return w && !w.specialWindow ? w : null;
    }
    // Which edges of the screen a snapped window touches. null: it isn't snapped, or in a tile of someone's own layout.
    function snapped(w) {
        if (!w.tile) return null;
        for (let t = w.tile; t; t = t.parent) {
            if (t === Workspace.rootTile(w.output, Workspace.currentDesktop)) return null;
        }
        const r = w.tile.relativeGeometry;
        return { top: r.y < 0.01, bottom: r.y + r.height > 0.99, wide: r.width > 0.99, left: r.x < 0.01 };
    }
    property var before: null       // where the active window was snapped until now
    function remember() { before = Workspace.activeWindow ? snapped(Workspace.activeWindow) : null; }
    // From a quarter, KDE's own Windows+Left and Right stop at the whole upper or lower half. Windows goes on to the other side.
    function moved() {
        const was = before;
        remember();
        if (!was || !before || !before.wide || was.wide || (was.top && was.bottom)) return;
        if (was.left) Workspace.slotWindowQuickTileRight();
        else Workspace.slotWindowQuickTileLeft();
    }
    function up() {
        const w = usable();
        if (!w || w.maximizeMode === 3) return;             // 3: maximised both ways
        const at = snapped(w);
        if (at && at.bottom && !at.wide) Workspace.slotWindowQuickTileTop();      // half -> top quarter, bottom quarter -> half
        else Workspace.slotWindowMaximize();
    }
    function down() {
        const w = usable();
        if (!w) return;
        const at = snapped(w);
        if (w.maximizeMode === 3) Workspace.slotWindowMaximize();                 // goes back to its size
        else if (at && at.top && !at.wide) Workspace.slotWindowQuickTileBottom(); // half -> bottom quarter, top quarter -> half
        else Workspace.slotWindowMinimize();
    }
    function newDesktop() {
        const before = Workspace.desktops.length;
        Workspace.createDesktop(before, "");
        if (Workspace.desktops.length > before) Workspace.currentDesktop = Workspace.desktops[before];    // 25 is the most
    }
    function closeDesktop() {       // KWin moves its windows to the one beside it
        if (Workspace.desktops.length > 1) Workspace.removeDesktop(Workspace.currentDesktop);
    }
    function minimiseOthers() {
        const here = Workspace.currentDesktop, w = Workspace.activeWindow;
        const others = Workspace.windows.filter(x => x !== w && x.normalWindow && x.minimizable && !x.minimized && !x.skipTaskbar
            && (x.onAllDesktops || x.desktops.includes(here)) && !(w && w.transientFor === x));
        if (others.length > 0) {
            others.forEach(x => x.minimized = true);
            tucked = others.map(x => String(x.internalId));
        } else {                    // the same keys again bring them back
            Workspace.windows.filter(x => x.minimized && tucked.includes(String(x.internalId))).forEach(x => x.minimized = false);
            tucked = [];
            if (w) Workspace.activeWindow = w;
        }
    }

    Connections {
        target: Workspace
        function onWindowActivated() { keys.remember(); }
    }
    Connections {
        target: Workspace.activeWindow
        function onRequestedTileChanged() { keys.moved(); }
    }
    ShortcutHandler {
        name: "Vatayana Snap Up"; sequence: "Meta+Up"
        text: i18nd("vatayana", "Snap up or maximise")
        onActivated: keys.up()
    }
    ShortcutHandler {
        name: "Vatayana Snap Down"; sequence: "Meta+Down"
        text: i18nd("vatayana", "Snap down or minimise")
        onActivated: keys.down()
    }
    ShortcutHandler {
        name: "Vatayana New Desktop"; sequence: "Meta+Ctrl+D"
        text: i18nd("vatayana", "New desktop")
        onActivated: keys.newDesktop()
    }
    ShortcutHandler {
        name: "Vatayana Close Desktop"; sequence: "Meta+Ctrl+F4"
        text: i18nd("vatayana", "Close this desktop")
        onActivated: keys.closeDesktop()
    }
    ShortcutHandler {
        name: "Vatayana Minimise Others"; sequence: "Meta+Home"
        text: i18nd("vatayana", "Minimise all other windows")
        onActivated: keys.minimiseOthers()
    }
    // These give the keys a name. The Start button in the taskbar hears them and does the work.
    ShortcutHandler {
        name: "Vatayana Quick Settings"; sequence: "Meta+A"
        text: i18nd("vatayana", "Quick settings")
    }
    ShortcutHandler {
        name: "Vatayana Notifications"; sequence: "Meta+N"
        text: i18nd("vatayana", "Notifications")
    }
    ShortcutHandler {
        name: "Vatayana Start Tools"; sequence: "Meta+X"
        text: i18nd("vatayana", "Tools of the Start button")
        onActivated: startButton.call()
    }
    DBusCall {
        id: startButton
        service: "org.kde.plasmashell"; path: "/PlasmaShell"; dbusInterface: "org.kde.PlasmaShell"; method: "activateLauncherMenu"
    }

    // The taskbar on every screen, if that's switched on in Welcome. What's called looks at that, and adds only what's missing.
    DBusCall {
        id: everyScreen
        service: "org.kde.plasmashell"; path: "/PlasmaShell"; dbusInterface: "org.kde.PlasmaShell"; method: "evaluateScript"
        arguments: ["loadTemplate('org.vatayana.everyscreen')"]
    }
    Timer {                         // a new screen first gets its desktop, and the taskbar its place
        id: soon
        interval: 4000
        onTriggered: if (Workspace.screens.length > 1) everyScreen.call()
    }
    Connections {
        target: Workspace
        function onScreensChanged() { soon.restart(); }
        function onWindowAdded(w) { if (w.dock) soon.restart(); }       // after signing in, or after a change of the layout
    }
}
