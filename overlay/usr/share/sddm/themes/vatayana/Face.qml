/* A person's picture in a circle, or their first letter if they haven't chosen one. */
import QtQuick 2.15
import QtGraphicalEffects 1.15

Rectangle {
    id: face
    property string picture
    property string name
    radius: width / 2
    gradient: Gradient {
        GradientStop { position: 0; color: "#e0a83c" }
        GradientStop { position: 1; color: "#8a5200" }
    }
    Text {
        anchors.centerIn: parent
        visible: !photo.visible
        text: face.name.charAt(0).toUpperCase()
        color: "white"
        font { pixelSize: Math.round(face.width * 0.45); weight: Font.DemiBold }
    }
    Image {
        id: photo
        anchors.fill: parent
        // SDDM's stand-in for "no picture" is called .face.icon too; our letter looks better.
        source: face.picture.indexOf("/sddm/faces/") >= 0 ? "" : face.picture
        visible: status === Image.Ready
        sourceSize: Qt.size(face.width * 2, face.height * 2)
        fillMode: Image.PreserveAspectCrop
        layer.enabled: true
        layer.effect: OpacityMask { maskSource: Rectangle { width: face.width; height: face.height; radius: width / 2 } }
    }
}
