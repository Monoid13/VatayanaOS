/* Vatayana's Start button, and the data the menu shows. The menu itself is Menu.qml. */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.kicker as Kicker
import org.kde.kcmutils as KCM

PlasmoidItem {
    id: everything

    readonly property Kicker.RootModel apps: Kicker.RootModel {
        autoPopulate: false
        appletInterface: everything
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showFavoritesPlaceholder: false
        onRefreshed: everything.all = count > 0 ? modelForRow(0) : null         // it makes a new list when an app comes or goes

        Component.onCompleted: {
            everything.usePins();
            if (!Plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites(Plasmoid.configuration.favoriteApps);
                }
                Plasmoid.configuration.favoritesPortedToKAstats = true;
            }
            refresh();
        }
    }
    property var all: null          // all apps, A to Z
    // With a taskbar on every screen, the extra Start buttons show the pinned apps of the main one.
    readonly property int pinnedWith: Plasmoid.configuration.pinnedWith
    onPinnedWithChanged: usePins()
    function usePins() { apps.favoritesModel.initForClient("org.vatayana.start.favorites.instance-" + (pinnedWith || Plasmoid.id)); }

    readonly property Kicker.RunnerModel found: Kicker.RunnerModel {
        appletInterface: everything
        favoritesModel: everything.apps.favoritesModel
        mergeResults: true
    }
    readonly property Kicker.RecentUsageModel recent: Kicker.RecentUsageModel {
        favoritesModel: everything.apps.favoritesModel
        shownItems: Kicker.RecentUsageModel.OnlyDocs
    }
    readonly property Kicker.SystemModel power: Kicker.SystemModel {
        favoritesModel: everything.apps.systemFavoritesModel
    }
    // What people look for with a right-click on Start in Windows. The names come from the apps themselves.
    readonly property Kicker.SimpleFavoritesModel tools: Kicker.SimpleFavoritesModel {
        favorites: ["org.kde.plasma-systemmonitor.desktop", "systemsettings.desktop", "org.kde.dolphin.desktop",
            "vatayana-network.desktop", "org.kde.partitionmanager.desktop", "org.kde.konsole.desktop"]
    }
    component Tool: PlasmaCore.Action {
        required property string app
        readonly property int row: everything.tools.favorites.indexOf(app)      // -1 if it's not installed any more
        visible: row >= 0
        text: visible ? everything.tools.data(everything.tools.index(row, 0), Qt.DisplayRole) : ""
        icon.name: visible ? everything.tools.data(everything.tools.index(row, 0), Qt.DecorationRole) : ""
        onTriggered: everything.tools.trigger(row, "", null)
    }

    Plasmoid.icon: "vatayana-start"
    toolTipMainText: i18nd("vatayana", "Start")
    toolTipSubText: ""
    // The menu is a window of our own, in the middle of the screen, instead of a pop-up over the button.
    preferredRepresentation: fullRepresentation
    fullRepresentation: MouseArea {
        id: startButton

        readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
        readonly property int side: upright ? width : height
        readonly property int place: Math.round(side * 1.4)       // as far from the next one as the apps are: the ring is wider than they are

        Layout.minimumWidth: upright ? 0 : place
        Layout.maximumWidth: upright ? Infinity : place
        Layout.minimumHeight: upright ? place : 0
        Layout.maximumHeight: upright ? place : Infinity
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.name: i18nd("vatayana", "Start")
        Accessible.role: Accessible.Button
        Accessible.onPressAction: menu.toggle()

        // Clicking the button while the menu is open first closes it, because the menu loses its place in
        // front. Remember that, so the click doesn't open it again.
        property bool wasOpen: false
        onPressed: wasOpen = menu.visible || menu.justClosed
        onClicked: wasOpen ? menu.close() : menu.open()
        Keys.onReturnPressed: menu.toggle()
        Keys.onEnterPressed: menu.toggle()
        Keys.onSpacePressed: menu.toggle()

        Rectangle {
            anchors.centerIn: parent
            width: Math.round(startButton.side * 0.84)
            height: width
            radius: 5
            color: Kirigami.Theme.textColor
            opacity: menu.visible ? 0.12 : startButton.containsMouse || startButton.activeFocus ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: 100 } }
        }
        Rectangle {     // a ring in the colour of the apps' icons, so the golden window stands out from the taskbar
            anchors.centerIn: parent
            width: Math.round(startButton.side * 0.4) * 2
            height: width
            radius: width / 2
            color: "#0b2350"
            border { width: Math.max(2, Math.round(startButton.side * 0.05)); color: Kirigami.Theme.textColor.hslLightness > 0.5 ? "#e8a51c" : "#1f8cf2" }
            antialiasing: true
            scale: startButton.pressed ? 0.86 : 1
            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
            Kirigami.Icon {
                anchors.centerIn: parent
                width: Math.round(startButton.side * 0.3) * 2
                height: width
                source: "vatayana-start"
            }
        }
        OneName { }     // the taskbar's previews: only the window's own title
        Menu {
            id: menu
            source: everything
            button: startButton
        }
        Connections {
            target: Plasmoid
            // The Windows-logo key, and Windows+X: KWin's script asks for the Start button too, right after its signal below.
            // With a button on every screen, KDE only tells the one on the screen in use.
            function onActivated() {
                if (toolsWanted.running) toolMenu.openRelative();
                else menu.toggle();
                toolsWanted.stop();
            }
        }
        PlasmaExtras.Menu {     // Windows+X: what a right-click shows
            id: toolMenu
            visualParent: startButton
            placement: PlasmaExtras.Menu.TopPosedLeftAlignedPopup
            Component.onCompleted: {
                for (const action of Plasmoid.contextualActions) addMenuItem(toolItem.createObject(toolMenu, { action: action }));
            }
        }
        Component { id: toolItem; PlasmaExtras.MenuItem {} }
        Timer { id: toolsWanted; interval: 1000 }
        // KDE gives a part of the taskbar one key only. These come from KWin: see /usr/share/kwin/scripts/vatayana-keys.
        DBus.SignalWatcher {
            busType: DBus.BusType.Session
            service: "org.kde.kglobalaccel"
            path: "/component/kwin"
            iface: "org.kde.kglobalaccel.Component"
            function dbusglobalShortcutPressed(component, action, time) {
                const name = String(action);        // it comes wrapped up
                if (name === "Vatayana Quick Settings") everything.press("org.kde.plasma.systemtray");
                else if (name === "Vatayana Notifications") everything.press("org.kde.plasma.notifications");
                else if (name === "Vatayana Start Tools") toolsWanted.restart();
            }
            function dbusglobalShortcutReleased() {}        // or it's logged each time that there's none
        }
    }

    // The same as a click on it, in the taskbar or in its tray. An extra taskbar has no tray, so only the main one answers.
    function press(plugin) {
        const bar = Plasmoid.containment.applets;
        const tray = bar.find(x => x.pluginName === "org.kde.plasma.systemtray");
        const found = [...bar, ...(tray?.applets ?? [])].find(x => x.pluginName === plugin);
        if (found) found.activated();
    }

    function openSettings(page) { KCM.KCMLauncher.openSystemSettings(page); }
    Kicker.ProcessRunner { id: runner }
    Plasmoid.contextualActions: [
        Tool { app: "org.kde.plasma-systemmonitor.desktop" },
        Tool { app: "systemsettings.desktop" },
        Tool { app: "org.kde.dolphin.desktop" },
        Tool { app: "vatayana-network.desktop" },
        Tool { app: "org.kde.partitionmanager.desktop" },
        Tool { app: "org.kde.konsole.desktop" },
        PlasmaCore.Action {
            text: i18nd("vatayana", "Edit the list of apps...")
            icon.name: "kmenuedit"
            onTriggered: runner.runMenuEditor()
        }
    ]
    Component.onCompleted: Plasmoid.activationTogglesExpanded = false

    // Searching pauses while everything it looks through is loaded. Do that now, not at the first letter typed.
    Timer {
        interval: 6000
        running: true
        onTriggered: {
            if (everything.found.query === "") {
                everything.found.query = "vatayana";
                everything.found.query = "";
            }
        }
    }
}
