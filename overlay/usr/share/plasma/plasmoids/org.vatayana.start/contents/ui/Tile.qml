/* One app or file, in any part of the Start menu: a tile (icon above) or a line (icon beside). */
import QtQuick 2.15
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.components 3.0 as PC3

MouseArea {
    id: tile

    property var source                // where it comes from, for opening it
    property int row: index
    property var picture
    property string title
    property string note: ""
    property bool line: false
    property int iconSize: 32
    property bool chosen: false        // picked with the arrow keys
    signal opened()
    signal menuWanted()

    hoverEnabled: true
    acceptedButtons: Qt.LeftButton | Qt.RightButton
    Accessible.name: title
    Accessible.role: Accessible.Button
    onClicked: mouse => mouse.button === Qt.RightButton ? menuWanted() : opened()

    Rectangle {
        anchors { fill: parent; margins: 2 }
        radius: 6
        color: PlasmaCore.Theme.textColor
        opacity: tile.pressed ? 0.05 : tile.chosen ? 0.12 : tile.containsMouse ? 0.08 : 0
    }
    PlasmaCore.IconItem {
        id: icon
        width: tile.iconSize; height: width
        x: tile.line ? 14 : (tile.width - width) / 2
        y: tile.line ? (tile.height - height) / 2 : 12
        source: tile.picture
        animated: false
        usesPlasmaTheme: false
        scale: tile.pressed ? 0.88 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
    }
    Column {
        x: tile.line ? icon.x + icon.width + 14 : 5
        y: tile.line ? (tile.height - height) / 2 : icon.y + icon.height + 7
        width: tile.width - x - (tile.line ? 10 : 5)
        PC3.Label {
            width: parent.width
            text: tile.title
            textFormat: Text.PlainText
            font.pixelSize: tile.line ? 13 : 12
            horizontalAlignment: tile.line ? Text.AlignLeft : Text.AlignHCenter
            wrapMode: tile.line ? Text.NoWrap : Text.Wrap
            maximumLineCount: tile.line ? 1 : 2
            elide: Text.ElideRight
        }
        PC3.Label {
            width: parent.width
            visible: text !== ""
            text: tile.note
            textFormat: Text.PlainText
            font.pixelSize: 11
            opacity: 0.65
            maximumLineCount: 1
            elide: Text.ElideRight
        }
    }
}
