/* One app or file, in any part of the Start menu: a tile (icon above) or a line (icon beside). */
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3

MouseArea {
    id: tile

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
    Accessible.onPressAction: opened()
    readonly property bool mirrored: Application.layoutDirection === Qt.RightToLeft
    onClicked: mouse => mouse.button === Qt.RightButton ? menuWanted() : opened()

    Rectangle {
        anchors { fill: parent; margins: 2 }
        radius: 6
        color: Kirigami.Theme.textColor
        opacity: tile.pressed ? 0.05 : tile.chosen ? 0.12 : tile.containsMouse ? 0.08 : 0
    }
    Rectangle {                        // the chosen line has a mark, as in Vatayana's own apps
        visible: tile.line && tile.chosen
        x: tile.mirrored ? tile.width - width - 2 : 2
        anchors.verticalCenter: parent.verticalCenter
        width: 3.5; height: 18; radius: 1.75
        color: Kirigami.Theme.textColor.hslLightness > 0.5 ? Qt.lighter(Kirigami.Theme.highlightColor, 1.7) : Kirigami.Theme.highlightColor      // seen at night too
    }
    Kirigami.Icon {
        id: icon
        width: tile.iconSize; height: width
        x: !tile.line ? (tile.width - width) / 2 : tile.mirrored ? tile.width - width - 14 : 14
        y: tile.line ? (tile.height - height) / 2 : 12
        source: tile.picture
        animated: false
        scale: tile.pressed ? 0.88 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
    }
    Column {
        x: !tile.line ? 5 : tile.mirrored ? 10 : icon.width + 28
        y: tile.line ? (tile.height - height) / 2 : icon.y + icon.height + 7
        width: tile.width - (tile.line ? icon.width + 38 : 10)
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
            horizontalAlignment: Text.AlignLeft
            font.pixelSize: 11
            opacity: 0.72
            maximumLineCount: 1
            elide: Text.ElideRight
        }
    }
}
