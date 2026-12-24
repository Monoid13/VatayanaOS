/* The thin strip at the very end of the taskbar: click it to see the desktop, and again to go back. */
import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.private.showdesktop 0.1

MouseArea {
    id: strip

    readonly property bool upright: plasmoid.formFactor === PlasmaCore.Types.Vertical
    Plasmoid.preferredRepresentation: Plasmoid.fullRepresentation
    Layout.minimumWidth: upright ? 0 : 10
    Layout.maximumWidth: upright ? Infinity : 10
    Layout.minimumHeight: upright ? 10 : 0
    Layout.maximumHeight: upright ? 10 : Infinity

    hoverEnabled: true
    Accessible.name: i18nd("vatayana", "Show desktop")
    Accessible.role: Accessible.Button
    onClicked: desktop.showingDesktop = !desktop.showingDesktop
    ShowDesktop { id: desktop }

    Rectangle {
        anchors.centerIn: parent
        width: strip.upright ? parent.width * 0.4 : 1
        height: strip.upright ? 1 : parent.height * 0.4
        color: PlasmaCore.Theme.textColor
        opacity: strip.containsMouse ? 0.7 : 0
        Behavior on opacity { NumberAnimation { duration: 120 } }
    }
}
