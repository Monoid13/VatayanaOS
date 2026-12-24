/* Vatayana's Start button, and the data the menu shows. The menu itself is Menu.qml. */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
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

        Component.onCompleted: {
            favoritesModel.initForClient("org.vatayana.start.favorites.instance-" + Plasmoid.id);
            if (!Plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites(Plasmoid.configuration.favoriteApps);
                }
                Plasmoid.configuration.favoritesPortedToKAstats = true;
            }
            refresh();
        }
    }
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

        Layout.minimumWidth: upright ? 0 : side
        Layout.maximumWidth: upright ? Infinity : side
        Layout.minimumHeight: upright ? side : 0
        Layout.maximumHeight: upright ? side : Infinity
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
            anchors { fill: parent; margins: Math.round(startButton.side * 0.08) }
            radius: 5
            color: Kirigami.Theme.textColor
            opacity: menu.visible ? 0.12 : startButton.containsMouse || startButton.activeFocus ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: 100 } }
        }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.round(startButton.side * 0.6)
            height: width
            source: "vatayana-start"
            scale: startButton.pressed ? 0.86 : 1
            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
        }
        Menu {
            id: menu
            source: everything
            button: startButton
        }
        Connections {
            target: Plasmoid
            function onActivated() { menu.toggle(); }     // the Windows-logo key
        }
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
