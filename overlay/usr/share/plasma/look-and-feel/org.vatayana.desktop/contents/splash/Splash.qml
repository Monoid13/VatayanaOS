/* Shown for a moment while the desktop loads: the sea under a golden sky, our mark, and a quiet pulse. */
import QtQuick

Rectangle {
    id: root
    color: "#0b1c2a"
    property int stage            // Plasma counts this up as it gets ready

    Image {
        anchors.fill: parent
        source: "file:///usr/share/wallpapers/Vatayana/contents/images/1920x1080.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 500 } }
    }
    Rectangle { anchors.fill: parent; color: "#0b1c2a"; opacity: 0.35 }
    Image {
        id: mark
        anchors.centerIn: parent
        source: "file:///usr/share/icons/hicolor/scalable/apps/vatayana-start.svg"
        sourceSize: Qt.size(128, 128)
    }
    Rectangle {
        anchors { top: mark.bottom; topMargin: 40; horizontalCenter: parent.horizontalCenter }
        width: 180; height: 4; radius: 2
        color: "#55ffffff"
        Rectangle {
            height: parent.height; radius: 2; color: "#ffe2a0"
            width: parent.width * Math.min(root.stage, 6) / 6
            Behavior on width { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }
        }
    }
}
