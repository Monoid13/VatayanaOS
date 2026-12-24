/* What the installer shows while it copies files: a few tips over the golden sea. */
import QtQuick 2.15
import "Words.js" as Words      // made by tools/translate.py

Rectangle {
    id: show
    color: "#2a1604"
    property int current: 0
    readonly property var tips: [
        ["Almost there", "Vatayana is being copied to your computer. This takes a few minutes."],
        ["Your desktop, your way", "Choose from three layouts, light or dark, and your own colour in the Welcome app."],
        ["Your documents just open", "LibreOffice opens and saves Word, Excel and PowerPoint files. Microsoft 365 is one click away in the Start menu."],
        ["Safe from the start", "The firewall is on, and security updates install by themselves."],
        ["Familiar keys", "Windows+E opens your files, Windows+L locks the screen, and Windows+Shift+S takes a screenshot."]
    ]
    function onActivate() { timer.restart() }
    function onLeave() { timer.stop() }

    Image { anchors.fill: parent; source: "sea.jpg"; fillMode: Image.PreserveAspectCrop }
    Column {
        id: tip
        anchors.centerIn: parent
        width: parent.width * 0.76
        spacing: 14
        Behavior on opacity { NumberAnimation { duration: 350 } }
        Text {
            width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            text: Words.find(show.tips[show.current][0], Qt.locale().name); color: "white"; font { family: "Inter"; pixelSize: 34; weight: Font.DemiBold }
        }
        Text {
            width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; lineHeight: 1.25
            text: Words.find(show.tips[show.current][1], Qt.locale().name); color: "#fff0cf"; font { family: "Inter"; pixelSize: 18 }
        }
    }
    Row {
        anchors { bottom: parent.bottom; bottomMargin: 26; horizontalCenter: parent.horizontalCenter }
        spacing: 9
        Repeater {
            model: show.tips.length
            Rectangle { width: 9; height: 9; radius: 5; color: index === show.current ? "#ffd27a" : "#66ffffff" }
        }
    }
    Timer {
        id: timer; interval: 9000; repeat: true; running: true
        onTriggered: { tip.opacity = 0; swap.start() }
    }
    Timer { id: swap; interval: 360; onTriggered: { show.current = (show.current + 1) % show.tips.length; tip.opacity = 1 } }
}
