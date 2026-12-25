/* Vatayana's golden sea, with waves that move. It keeps still whenever moving would cost something that matters more:
   on battery, without a graphics chip, and for people who have switched animations off. */
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as P5Support

WallpaperItem {
    id: root
    readonly property bool plugged: { const ac = power.data["AC Adapter"]; return !ac || ac["Plugged in"] !== false; }
    readonly property bool moving: configuration.Speed > 0 && Kirigami.Units.longDuration > 1 && (plugged || configuration.OnBattery)
        && GraphicsInfo.api !== GraphicsInfo.Software

    P5Support.DataSource { id: power; engine: "powermanagement"; connectedSources: ["AC Adapter"] }

    Rectangle { anchors.fill: parent; color: "#2a1604" }
    Image {     // the whole picture, cut off at the sides or at the top and bottom, like other wallpapers
        id: picture
        readonly property real bigger: Math.max(root.width / 16, root.height / 9)
        readonly property bool night: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
        anchors.centerIn: parent
        width: 16 * bigger; height: 9 * bigger
        source: "file:///usr/share/wallpapers/Vatayana/contents/images" + (night ? "_dark/" : "/")
            + (width * Screen.devicePixelRatio > 2000 ? "3840x2160.jpg" : "1920x1080.jpg")
        asynchronous: true
        retainWhileLoading: true
        onStatusChanged: if (status !== Image.Loading) { root.loading = false; }
    }
    Image { id: tile; source: "waves.png"; visible: false }
    ShaderEffect {
        id: sea
        anchors.fill: picture
        opacity: root.moving && picture.status === Image.Ready && tile.status === Image.Ready ? 1 : 0
        visible: opacity > 0 && status !== ShaderEffect.Error
        Behavior on opacity { NumberAnimation { duration: 800 } }
        property var picture: picture
        property var waves: ShaderEffectSource { sourceItem: tile; live: false; mipmap: true; smooth: true; wrapMode: ShaderEffectSource.Repeat }
        property real time: 0
        property real across: width * Screen.devicePixelRatio
        property real night: picture.night ? 1 : 0
        fragmentShader: "sea.frag.qsb"
    }
    Timer {     // 30 pictures a second. The clock says how far the waves have come, so they keep their pace when a picture is late
        property real last: 0
        interval: 33; repeat: true
        running: sea.visible
        onRunningChanged: last = 0
        onTriggered: {
            const now = Date.now();
            sea.time = (sea.time + (last ? Math.min(now - last, 200) : interval) / 1000 * root.configuration.Speed / 100) % 7200;
            last = now;
        }
    }
}
