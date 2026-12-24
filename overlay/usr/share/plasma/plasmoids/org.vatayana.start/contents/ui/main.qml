/* Vatayana's Start button, and the data the menu shows. The menu itself is Menu.qml. */
import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.private.kicker 0.1 as Kicker
import org.kde.kquickcontrolsaddons 2.0 as KQuickAddons

Item {
    id: everything

    readonly property Kicker.RootModel apps: Kicker.RootModel {
        autoPopulate: false
        appletInterface: plasmoid
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showRecentContacts: false
        showFavoritesPlaceholder: false

        Component.onCompleted: {
            favoritesModel.initForClient("org.vatayana.start.favorites.instance-" + plasmoid.id);
            if (!plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites(plasmoid.configuration.favoriteApps);
                }
                plasmoid.configuration.favoritesPortedToKAstats = true;
            }
            refresh();
        }
    }
    readonly property Kicker.RunnerModel found: Kicker.RunnerModel {
        appletInterface: plasmoid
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

    Plasmoid.icon: "vatayana-start"
    Plasmoid.toolTipMainText: i18nd("vatayana", "Start")
    Plasmoid.toolTipSubText: ""
    // The menu is a window of our own, in the middle of the screen, instead of a pop-up over the button.
    Plasmoid.preferredRepresentation: Plasmoid.fullRepresentation
    Plasmoid.fullRepresentation: MouseArea {
        id: startButton

        readonly property bool upright: plasmoid.formFactor === PlasmaCore.Types.Vertical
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
        Keys.onSpacePressed: menu.toggle()

        Rectangle {
            anchors { fill: parent; margins: Math.round(startButton.side * 0.08) }
            radius: 5
            color: PlasmaCore.Theme.textColor
            opacity: menu.visible ? 0.12 : startButton.containsMouse ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: 100 } }
        }
        PlasmaCore.IconItem {
            anchors.centerIn: parent
            width: Math.round(startButton.side * 0.6)
            height: width
            source: "vatayana-start"
            roundToIconSize: false
            usesPlasmaTheme: false
            scale: startButton.pressed ? 0.86 : 1
            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
        }
        Menu {
            id: menu
            source: everything
            button: startButton
        }
        Connections {
            target: plasmoid
            function onActivated() { menu.toggle(); }     // the Windows-logo key
        }
    }

    function openSettings(page) { KQuickAddons.KCMShell.openSystemSettings(page); }
    function action_menuedit() { runner.runMenuEditor(); }
    Kicker.ProcessRunner { id: runner }
    Component.onCompleted: {
        if (plasmoid.hasOwnProperty("activationTogglesExpanded")) {
            plasmoid.activationTogglesExpanded = false;
        }
        plasmoid.setAction("menuedit", i18nd("vatayana", "Edit the list of apps..."), "kmenuedit");
    }
}
