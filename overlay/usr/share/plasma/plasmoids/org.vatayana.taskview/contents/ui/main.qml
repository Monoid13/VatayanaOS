/* The button beside Start that shows all windows and desktops, as Windows+Tab does. */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: view

    preferredRepresentation: fullRepresentation
    toolTipMainText: i18nd("vatayana", "All windows and desktops")
    toolTipSubText: "Windows+Tab"
    Plasmoid.icon: "vatayana-all-windows"
    Plasmoid.contextualActions: PlasmaCore.Action {     // KDE has this too, but only while the taskbar is being changed
        text: i18nd("vatayana", "Remove this button")
        icon.name: "list-remove"
        onTriggered: Plasmoid.internalAction("remove").trigger()
    }

    fullRepresentation: MouseArea {
        id: button

        readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
        readonly property int side: upright ? width : height
        readonly property int place: Math.round(side * 1.25)      // as far apart as the apps beside it

        Layout.minimumWidth: upright ? 0 : place
        Layout.maximumWidth: upright ? Infinity : place
        Layout.minimumHeight: upright ? place : 0
        Layout.maximumHeight: upright ? place : Infinity
        activeFocusOnTab: true
        Accessible.name: i18nd("vatayana", "All windows and desktops")
        Accessible.role: Accessible.Button
        Accessible.onPressAction: show()
        onClicked: show()
        Keys.onReturnPressed: show()
        Keys.onEnterPressed: show()
        Keys.onSpacePressed: show()

        function show() {
            DBus.SessionBus.asyncCall({
                service: "org.kde.kglobalaccel", path: "/component/kwin", iface: "org.kde.kglobalaccel.Component",
                member: "invokeShortcut", arguments: ["Overview"], signature: "(s)"
            });
        }

        PlasmaCore.ToolTipArea {        // KDE only does this by itself for a button that opens a pop-up
            id: tip                     // the mouse is over this one, not the button
            anchors.fill: parent
            mainText: view.toolTipMainText
            subText: view.toolTipSubText
        }
        Rectangle {
            anchors.centerIn: parent
            width: Math.round(button.side * 0.84)
            height: width
            radius: 5
            color: Kirigami.Theme.textColor
            opacity: tip.containsMouse || button.activeFocus ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: 100 } }
        }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.round(button.side * 0.82)
            height: width
            source: "vatayana-all-windows"
            scale: button.pressed ? 0.86 : 1
            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
        }
    }
}
