/* After a window is snapped, the free side shows the other windows. A click puts one there. */
import QtQuick
import org.kde.kwin
import "snap.js" as Snap

Item {
    id: assist

    property var last: null         // where the active window was snapped until now
    property var from: null         // where it was when a drag began
    property bool byEdge: false     // the mouse was at the screen's edge
    property bool quiet: false      // KWin itself is moving windows, for another desktop or screen
    property var snapped: null      // the window the previews are for
    property var free: null         // the tile they fill
    property var choice: []
    property var bars: []           // taskbars that could slide in below the previews
    property var previews: null
    property var panel: null

    function rootOf(tile) {
        const middle = Snap.middle(tile.absoluteGeometry), screen = Workspace.screenAt(Qt.point(middle.x, middle.y));
        return screen ? { screen: screen, own: Workspace.rootTile(screen, Workspace.currentDesktop),
                          area: Workspace.clientArea(Workspace.MaximizeArea, screen, Workspace.currentDesktop) } : null;
    }
    function spotOf(w) {
        if (!w || !w.tile) return null;
        const on = rootOf(w.tile);
        return on ? Snap.spot(w.tile, on.own) : null;
    }
    function close() {
        soon.stop();
        if (panel) {
            panel.visible = false;      // at once, so that it can't take another click
            panel.destroy();
            panel = null;
        }
        snapped = null; free = null; choice = []; bars = [];
    }
    // Windows that go back to their tiles by themselves do so in the same moment as one of these signals.
    function disturbed() {
        close();
        quiet = true; from = null;
        Qt.callLater(settled);
    }
    function settled() {
        quiet = false;
        last = spotOf(Workspace.activeWindow);
    }
    function tileChanged() {
        if (quiet) return;
        close();
        const w = Workspace.activeWindow, on = w && w.tile ? rootOf(w.tile) : null;
        byEdge = !!on && Snap.nearEdge(Workspace.cursorPos, on.area);
        soon.restart();
    }
    function offer() {
        const w = Workspace.activeWindow;
        if (w && w.move) return;        // still being dragged
        const at = spotOf(w), now = Snap.snappedNow(at, last, from, byEdge);
        last = at; from = null;
        if (!now || w.minimized || w.fullScreen || w.resize || Workspace.isEffectActive("overview")) return;
        const windows = Array.from(Workspace.stackingOrder);
        const tile = Snap.freeTile(at, windows.filter(x => x !== w), Workspace.currentDesktop);
        const found = tile ? Snap.others(windows, w, Workspace.currentDesktop, Workspace.currentActivity) : [];
        if (!found.length) return;
        const r = Snap.place(tile.absoluteGeometry, rootOf(tile).area);
        if (r.width < 200 || r.height < 150 || windows.some(x => Snap.inTheWay(x, r))) return;
        if (!previews) previews = Qt.createComponent("Panel.qml");      // only read when it's needed the first time
        if (previews.status !== Component.Ready) {
            console.warn(previews.errorString());
            return;
        }
        snapped = w; free = tile; choice = found; bars = windows.filter(x => x.dock);
        panel = previews.createObject(holder, { x: r.x, y: r.y, width: r.width, height: r.height, windows: Qt.binding(() => assist.choice) });
        if (panel) panel.visible = true;
    }
    function pick(w) {
        const tile = free;
        const there = tile && w && choice.includes(w) && !w.deleted;
        close();
        if (!there) return;
        w.minimized = false;
        tile.manage(w);
        Workspace.activeWindow = w;
    }

    Connections {
        target: Workspace
        function onWindowActivated() { assist.disturbed(); }
        function onCurrentDesktopChanged() { assist.disturbed(); }
        function onCurrentActivityChanged() { assist.disturbed(); }
        function onScreensChanged() { assist.disturbed(); }
        function onVirtualScreenGeometryChanged() { assist.disturbed(); }
        function onWindowAdded(w) {
            if (!assist.panel) return;
            if (w.caption === assist.panel.title && !w.wantsInput) w.skipSwitcher = true;   // not in Windows+Tab
            else assist.close();        // a menu, a message, a new window: the person or the computer is busy with something else
        }
        function onWindowRemoved(w) {
            if (!assist.panel || !assist.choice.includes(w)) return;
            assist.choice = assist.choice.filter(x => x !== w);
            if (!assist.choice.length) assist.close();
        }
    }
    Connections {
        target: Workspace.activeWindow
        function onRequestedTileChanged() { assist.tileChanged(); }
        function onInteractiveMoveResizeStarted() {
            assist.close();
            if (!Workspace.activeWindow.move) return;
            assist.from = assist.spotOf(Workspace.activeWindow);
            assist.last = null;
        }
        function onInteractiveMoveResizeFinished() {
            if (soon.running) return;
            assist.from = null;
            assist.last = assist.spotOf(Workspace.activeWindow);
        }
    }
    Connections {       // no script hears the keyboard, but many windows change their title when someone types
        target: assist.snapped
        function onCaptionChanged() { assist.close(); }
        function onMinimizedChanged() { assist.close(); }
        function onMaximizedChanged() { assist.close(); }
        function onFullScreenChanged() { assist.close(); }
        function onClosed() { assist.close(); }
    }
    Instantiator {      // a taskbar that hides itself would come out behind the previews
        model: assist.bars
        delegate: Connections {
            required property var modelData
            target: modelData
            function onHiddenChanged() { if (!modelData.hidden) Qt.callLater(assist.close); }
        }
    }
    QtObject { id: holder }     // Qt never shows a window whose parent is an item without a window
    Timer {             // the snapped window is drawn first
        id: soon
        interval: 250
        onTriggered: assist.offer()
    }
    Connections {
        target: assist.panel
        // Later, because the window can't go while it's still busy with the click
        function onPicked(w) { Qt.callLater(assist.pick, w); }
        function onDone() { Qt.callLater(assist.close); }
    }
}
