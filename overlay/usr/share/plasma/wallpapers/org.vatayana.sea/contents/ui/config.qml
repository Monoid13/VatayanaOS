/* Right-click the desktop > Desktop and Wallpaper: how the sea moves. */
import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: root
    twinFormLayouts: parentLayout
    property var parentLayout
    property alias formLayout: root
    property int cfg_Speed
    property alias cfg_OnBattery: battery.checked

    Controls.ComboBox {
        Kirigami.FormData.label: i18nd("vatayana", "Waves:")
        textRole: "text"; valueRole: "value"
        model: [{ text: i18nd("vatayana", "Calm"), value: 60 }, { text: i18nd("vatayana", "Normal"), value: 100 },
                { text: i18nd("vatayana", "Lively"), value: 160 }, { text: i18nd("vatayana", "Still"), value: 0 }]
        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(root.cfg_Speed))
        onActivated: root.cfg_Speed = currentValue
    }
    Controls.CheckBox { id: battery; text: i18nd("vatayana", "Also move on battery") }
}
