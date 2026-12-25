/* The previews. KWin never gives a window like this the keyboard, so typing goes on in the snapped window. */
import QtQuick
import org.kde.kwin
import org.kde.kirigami as Kirigami
import "snap.js" as Snap

Window {
    id: panel

    property var windows: []
    readonly property int gap: Kirigami.Units.largeSpacing
    readonly property int caption: Kirigami.Units.gridUnit * 2
    readonly property var plan: Snap.grid(windows.length, width - 2 * gap, height - strip.height - gap, caption + 2 * gap)

    signal picked(var w)
    signal done()

    title: "vatayana-snap"
    visible: false
    flags: Qt.BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    onSceneGraphError: panel.done()

    Timer {     // it goes by itself: nothing tells it that someone types or clicks in the snapped window
        id: life
        interval: 6000
        running: panel.visible
        onTriggered: panel.done()
    }

    Item {
        anchors.fill: parent
        LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true

        Rectangle {     // solid: nothing here is ever there without being seen
            anchors.fill: parent
            color: Qt.alpha(Kirigami.Theme.backgroundColor, 1)
        }
        HoverHandler {
            onPointChanged: if (hovered) { life.interval = 6000; life.restart(); }
            onHoveredChanged: if (!hovered) { life.interval = 1500; life.restart(); }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.AllButtons
            onClicked: panel.done()
        }
        Item {
            id: strip
            width: parent.width
            height: Kirigami.Units.gridUnit * 2 + panel.gap

            Rectangle {
                anchors { right: parent.right; top: parent.top; margins: panel.gap / 2 }
                width: Kirigami.Units.gridUnit * 2
                height: width
                radius: 4
                color: Qt.alpha(Kirigami.Theme.textColor, away.containsMouse ? 0.12 : 0)
                Repeater {      // a cross
                    model: [45, -45]
                    delegate: Rectangle {
                        required property int modelData
                        anchors.centerIn: parent
                        width: 14
                        height: 1.4
                        rotation: modelData
                        antialiasing: true
                        color: Kirigami.Theme.textColor
                    }
                }
                MouseArea {
                    id: away
                    anchors.fill: parent
                    hoverEnabled: true
                    Accessible.role: Accessible.Button
                    Accessible.name: i18nd("vatayana", "Close the previews")
                    onClicked: panel.done()
                }
            }
        }
        Grid {
            id: cards
            anchors.horizontalCenter: parent.horizontalCenter
            y: strip.height + Math.max(0, (parent.height - strip.height - panel.gap - height) / 2)
            columns: panel.plan ? panel.plan.columns : 1

            Repeater {
                model: panel.plan ? panel.windows.slice(0, panel.plan.count) : []
                delegate: MouseArea {
                    id: card
                    required property var modelData
                    width: panel.plan ? panel.plan.width : 0
                    height: panel.plan ? panel.plan.height : 0
                    hoverEnabled: true
                    Accessible.role: Accessible.Button
                    Accessible.name: name.text
                    onClicked: panel.picked(modelData)

                    Rectangle {
                        anchors { fill: parent; margins: panel.gap / 2 }
                        radius: 8
                        color: Qt.alpha(Kirigami.Theme.textColor, card.pressed ? 0.16 : card.containsMouse ? 0.1 : 0.05)
                        border.color: card.containsMouse ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.12)
                    }
                    Kirigami.Icon {
                        id: icon
                        anchors { left: parent.left; leftMargin: panel.gap * 1.5; verticalCenter: name.verticalCenter }
                        width: Kirigami.Units.iconSizes.small
                        height: width
                        source: card.modelData ? card.modelData.icon : ""
                    }
                    Text {
                        id: name
                        anchors { left: icon.right; right: parent.right; top: parent.top; leftMargin: panel.gap; rightMargin: panel.gap * 1.5; topMargin: panel.gap / 2 }
                        height: panel.caption
                        text: card.modelData ? card.modelData.caption : ""
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        horizontalAlignment: Text.AlignLeft
                        verticalAlignment: Text.AlignVCenter
                        color: Kirigami.Theme.textColor
                    }
                    WindowThumbnail {
                        anchors { left: parent.left; right: parent.right; top: name.bottom; bottom: parent.bottom; margins: panel.gap * 1.5; topMargin: 0 }
                        client: card.modelData
                    }
                }
            }
        }
    }
}
