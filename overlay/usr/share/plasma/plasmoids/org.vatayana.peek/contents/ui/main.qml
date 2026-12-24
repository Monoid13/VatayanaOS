/* The thin strip at the very end of the taskbar: click it to see the desktop, and again to go back. */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.kwindowsystem

PlasmoidItem {
    id: strip

    readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Layout.minimumWidth: upright ? 0 : 10
    Layout.maximumWidth: upright ? Infinity : 10
    Layout.minimumHeight: upright ? 10 : 0
    Layout.maximumHeight: upright ? 10 : Infinity

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        Accessible.name: i18nd("vatayana", "Show desktop")
        Accessible.role: Accessible.Button
        Accessible.onPressAction: area.clicked(null)
        onClicked: KWindowSystem.showingDesktop = !KWindowSystem.showingDesktop
    }
    Rectangle {
        anchors.centerIn: parent
        width: strip.upright ? parent.width * 0.4 : 1
        height: strip.upright ? 1 : parent.height * 0.4
        color: Kirigami.Theme.textColor
        opacity: area.containsMouse ? 0.7 : 0
        Behavior on opacity { NumberAnimation { duration: 120 } }
    }
}
