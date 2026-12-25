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
    Plasmoid.icon: "preferences-system-windows-effect-overview"
    Plasmoid.contextualActions: PlasmaCore.Action {     // KDE has this too, but only while the taskbar is being changed
        text: i18nd("vatayana", "Remove this button")
        icon.name: "list-remove"
        onTriggered: Plasmoid.internalAction("remove").trigger()
    }

    fullRepresentation: MouseArea {
        id: button

        readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
        readonly property int side: upright ? width : height
        readonly property int unit: Math.round(side * 0.09)

        Layout.minimumWidth: upright ? 0 : side
        Layout.maximumWidth: upright ? Infinity : side
        Layout.minimumHeight: upright ? side : 0
        Layout.maximumHeight: upright ? side : Infinity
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
            anchors { fill: parent; margins: Math.round(button.side * 0.08) }
            radius: 5
            color: Kirigami.Theme.textColor
            opacity: tip.containsMouse || button.activeFocus ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: 100 } }
        }
        Item {                  // two windows, one behind the other
            anchors.centerIn: parent
            width: button.unit * 6
            height: button.unit * 5
            scale: button.pressed ? 0.86 : 1
            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }

            Rectangle {
                anchors { right: parent.right; bottom: parent.bottom }
                width: button.unit * 4
                height: button.unit * 3.5
                radius: 2
                color: Kirigami.Theme.textColor
                opacity: 0.4
            }
            Rectangle {
                width: button.unit * 4.5
                height: button.unit * 3.5
                radius: 2
                color: Kirigami.Theme.backgroundColor
                border { width: Math.max(1, Math.round(button.side / 32)); color: Kirigami.Theme.textColor }
            }
        }
    }
}
