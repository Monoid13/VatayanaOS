/* A taskbar preview shows the app's name above the window's own title: "Firefox" above "Mozilla Firefox". As on Windows, one is
   enough. The taskbar is KDE's and has no setting for it, so this takes the name away in the running one. If KDE changes that
   part, nothing is found here and the name just shows again. */
import QtQuick

Item {
    id: one

    property Item previews: null        // KDE's openWindowToolTipDelegate, which all windows' previews share
    property int tries: 0

    function find(item, depth) {
        if (item.toString().startsWith("ToolTipDelegate") && item.appName !== undefined && item.windows !== undefined)
            return item;
        for (let i = 0; depth && i < item.children.length; ++i) {
            const found = find(item.children[i], depth - 1);
            if (found)
                return found;
        }
        return null;
    }

    function clear() {
        if (previews && previews.isWin && previews.appName !== "")
            previews.appName = "";
    }

    Connections {
        target: one.previews
        function onAppNameChanged() { one.clear(); }
        function onWindowsChanged() { one.clear(); }
    }
    Timer {         // the taskbar's apps come a little later than the Start menu
        interval: 2000; repeat: true
        running: !one.previews && one.tries < 60
        onTriggered: {
            ++one.tries;
            one.previews = one.Window.window ? one.find(one.Window.window.contentItem, 40) : null;
        }
    }
}
