/* For a bar of apps without a Start button, such as the dock: nothing to see, it only does what OneName.qml says. */
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import "../../../org.vatayana.start/contents/ui" as Start

PlasmoidItem {
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    Start.OneName { }       // not in a representation: KDE doesn't load those while it's hidden
}
