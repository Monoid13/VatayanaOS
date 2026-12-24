/* The lock screen: the same as the sign-in screen, for the person who is already signed in.
   First the picture with the time; a click or any key brings up the password. */
import QtQuick 2.15
import QtQuick.Controls 2.15
import QtGraphicalEffects 1.15
import org.kde.kirigami 2.15 as Kirigami
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.workspace.components 2.0 as Workspace
import org.kde.plasma.private.sessions 2.0

Item {
    id: root
    implicitWidth: 1280; implicitHeight: 800

    // Plasma sets and calls these
    property bool debug: false
    property string notification
    signal clearPassword()
    property bool viewVisible: false
    property bool suspendToRamSupported: false
    property bool suspendToDiskSupported: false
    signal suspendToDisk()
    signal suspendToRam()

    property bool covered: true
    property bool busy: false
    property bool asked: false          // was a password (or finger) wanted at all?
    property bool open: false
    property bool begun: false

    function uncover() {
        covered = false;
        password.forceActiveFocus();
        if (!begun) { begun = true; authenticator.tryUnlock(); }
    }
    function cover() { password.text = ""; covered = true; anyKey.forceActiveFocus(); }
    function unlock() {
        if (open) { Qt.quit(); return; }
        if (busy) { return; }
        busy = true;
        notification = "";
        authenticator.respond(password.text);
    }
    onClearPassword: password.text = ""

    Connections {
        target: authenticator
        function onPromptForSecret(message) { root.asked = true; root.busy = false; password.forceActiveFocus(); }
        function onPrompt(message) { root.asked = true; root.busy = false; root.notification = message; password.forceActiveFocus(); }
        function onInfoMessage(message) { root.asked = true; root.notification = message; }      // "Place your finger on the reader"
        function onErrorMessage(message) { root.notification = message; }
        function onFailed() {
            root.notification = i18nd("vatayana", "That isn't right. Try again.");
            password.text = "";
            shake.restart();
            again.restart();
        }
        function onSucceeded() {
            if (root.asked) { Qt.quit(); } else { root.open = true; root.busy = false; }
        }
    }
    Timer { id: again; interval: 1500; onTriggered: authenticator.tryUnlock() }
    Timer {     // nobody is typing: go back to the time
        interval: 20000
        running: !root.covered && password.text === "" && !root.busy
        onTriggered: root.cover()
    }
    SessionManagement { id: sessions; onAboutToSuspend: root.cover() }
    SessionsModel { id: people; showNewSessionEntry: false }
    PlasmaCore.DataSource { id: capsLock; engine: "keystate"; connectedSources: "Caps Lock" }

    //-- Behind everything: the person's own lock screen picture, which Plasma provides ---------------------
    FastBlur {
        anchors.fill: parent
        source: wallpaper
        radius: 64
        opacity: root.covered ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 260 } }
    }
    Rectangle {
        anchors.fill: parent
        color: "#1c1004"
        opacity: root.covered ? 0.12 : 0.38
        Behavior on opacity { NumberAnimation { duration: 260 } }
    }

    //-- The time ----------------------------------------------------------------------------------------------
    Item {
        id: cover
        width: parent.width; height: parent.height
        y: root.covered ? 0 : -height * 0.35
        opacity: root.covered ? 1 : 0
        visible: opacity > 0
        Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: 200 } }

        property date now: new Date()
        Timer { interval: 1000; running: true; repeat: true; onTriggered: cover.now = new Date() }
        layer.enabled: true
        layer.effect: DropShadow { radius: 14; samples: 29; color: "#80000000"; verticalOffset: 1 }
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.13
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(cover.now, /ap/i.test(Qt.locale().timeFormat(Locale.ShortFormat)) ? "h:mm ap" : "HH:mm").replace(/\s?[ap]\.?m\.?$/i, "")
                color: "white"
                font { pixelSize: Math.round(root.height * 0.15); weight: Font.DemiBold; letterSpacing: -2 }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: /^zh/.test(Qt.locale().name) ? cover.now.toLocaleDateString(Qt.locale(), "M月d日 dddd") : cover.now.toLocaleDateString(Qt.locale(), "dddd d MMMM")
                color: "white"
                font { pixelSize: Math.round(root.height * 0.032); weight: Font.Medium }
            }
        }
        Loader {    // what's playing, with pause and skip
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 60 }
            width: 420; height: item ? item.implicitHeight : 0
            active: typeof config === "undefined" || config.showMediaControls !== false
            source: "../../../org.kde.breeze.desktop/contents/lockscreen/MediaControls.qml"
        }
    }
    MouseArea {
        anchors.fill: parent
        enabled: root.covered
        onClicked: root.uncover()
        onWheel: root.uncover()
    }
    Item {
        id: anyKey
        focus: true
        Keys.onPressed: event => {
            if (!root.covered) { return; }
            // If someone starts typing their password straight away, keep the first letter.
            const letter = event.text.length === 1 && event.text >= "!" ? event.text : "";
            root.uncover();
            if (letter) { password.insert(0, letter); }
            event.accepted = true;
        }
    }

    //-- Unlocking -----------------------------------------------------------------------------------------------
    component Corner: MouseArea {
        id: corner
        property string icon
        property string label
        width: 44; height: 44
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.name: label
        Accessible.role: Accessible.Button
        Keys.onReturnPressed: corner.clicked(null)
        Keys.onSpacePressed: corner.clicked(null)
        Rectangle { anchors.fill: parent; radius: 6; color: "white"; opacity: corner.pressed ? 0.12 : corner.containsMouse || corner.activeFocus ? 0.2 : 0 }
        Kirigami.Icon { anchors.centerIn: parent; width: 22; height: 22; source: corner.icon; color: "white"; isMask: true }
        ToolTip.visible: containsMouse
        ToolTip.delay: 600
        ToolTip.text: label
    }

    Item {
        anchors.fill: parent
        opacity: root.covered ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 260 } }

        Column {
            id: middle
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round((screenKeys.visible ? parent.height - screenKeys.height : parent.height) * 0.46 - height / 2)
            spacing: 20

            SequentialAnimation {
                id: shake
                NumberAnimation { target: middle; property: "anchors.horizontalCenterOffset"; to: 12; duration: 50 }
                NumberAnimation { target: middle; property: "anchors.horizontalCenterOffset"; to: -10; duration: 80 }
                NumberAnimation { target: middle; property: "anchors.horizontalCenterOffset"; to: 0; duration: 60 }
            }
            Face {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 172; height: 172
                visible: !screenKeys.visible
                picture: kscreenlocker_userImage
                name: kscreenlocker_userName
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: kscreenlocker_userName
                textFormat: Text.PlainText
                color: "white"
                font { pixelSize: 28; weight: Font.DemiBold }
            }
            TextField {
                id: password
                anchors.horizontalCenter: parent.horizontalCenter
                width: 296; height: 38
                leftPadding: 14; rightPadding: 76
                color: "white"
                placeholderTextColor: "#c8ffffff"
                selectionColor: "#a66a00"
                selectedTextColor: "white"
                font.pixelSize: 14
                verticalAlignment: TextInput.AlignVCenter
                selectByMouse: true
                placeholderText: root.open ? i18nd("vatayana", "Press Enter to unlock") : i18nd("vatayana", "Password or PIN")
                echoMode: eye.pressed ? TextInput.Normal : TextInput.Password
                passwordCharacter: "●"
                readOnly: root.busy
                onAccepted: root.unlock()
                Keys.onEscapePressed: root.cover()
                background: Rectangle {
                    radius: 6
                    color: password.activeFocus ? "#a01c1004" : "#5a1c1004"
                    border { width: 1; color: "#66ffffff" }
                    Rectangle {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
                        height: 2; radius: 1
                        color: password.activeFocus ? "#ffd27a" : "#88ffffff"
                    }
                }
                MouseArea {
                    id: eye
                    anchors { right: go.left; verticalCenter: parent.verticalCenter }
                    width: 34; height: 32
                    visible: password.text !== ""
                    cursorShape: Qt.ArrowCursor
                    Accessible.name: i18nd("vatayana", "Show the password while held")
                    Kirigami.Icon { anchors.centerIn: parent; width: 16; height: 16; source: "view-visible"; color: "white"; isMask: true }
                }
                MouseArea {
                    id: go
                    anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter }
                    width: 36; height: 32
                    hoverEnabled: true
                    cursorShape: Qt.ArrowCursor
                    Accessible.name: i18nd("vatayana", "Unlock")
                    Accessible.role: Accessible.Button
                    onClicked: root.unlock()
                    Rectangle { anchors.fill: parent; radius: 4; color: "white"; opacity: go.containsMouse ? 0.22 : 0 }
                    Text { anchors.centerIn: parent; text: root.busy ? "…" : "→"; color: "white"; font.pixelSize: 18 }
                }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.notification !== "" ? root.notification
                    : capsLock.data["Caps Lock"] && capsLock.data["Caps Lock"]["Locked"] ? i18nd("vatayana", "Caps Lock is on") : " "
                textFormat: Text.PlainText
                color: "white"
                font.pixelSize: 14
            }
        }

        Row {
            anchors { right: parent.right; bottom: parent.bottom; margins: 24 }
            visible: !screenKeys.visible
            spacing: 6
            MouseArea {
                visible: layouts.hasMultipleKeyboardLayouts
                width: 52; height: 44
                hoverEnabled: true
                Accessible.name: i18nd("vatayana", "Keyboard language")
                Accessible.role: Accessible.Button
                onClicked: { layouts.keyboardLayout.switchToNextLayout(); password.forceActiveFocus(); }
                Rectangle { anchors.fill: parent; radius: 6; color: "white"; opacity: parent.containsMouse ? 0.2 : 0 }
                Workspace.KeyboardLayoutSwitcher { id: layouts; anchors.fill: parent; acceptedButtons: Qt.NoButton }
                Text { anchors.centerIn: parent; text: layouts.layoutNames.shortName.toUpperCase(); color: "white"; font { pixelSize: 14; weight: Font.DemiBold } }
            }
            Corner {
                icon: "input-keyboard-symbolic"; label: i18nd("vatayana", "On-screen keyboard")
                visible: screenKeys.status === Loader.Ready
                onClicked: { screenKeys.wanted = true; password.focus = false; password.forceActiveFocus(); Qt.inputMethod.show(); }
            }
            Corner {
                icon: "system-switch-user-symbolic"; label: i18nd("vatayana", "Another person")
                visible: people.canStartNewSession && people.canSwitchUser
                onClicked: people.startNewSession(true)
            }
            Corner { icon: "system-suspend-symbolic"; label: i18nd("vatayana", "Sleep"); visible: root.suspendToRamSupported; onClicked: root.suspendToRam() }
        }
    }

    Loader {
        id: screenKeys
        property bool wanted: false
        source: "Keys.qml"
        width: Math.min(parent.width, 1100)
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        visible: wanted && !root.covered && status === Loader.Ready && item.shown
        height: visible ? item.height : 0
    }
    Component.onCompleted: anyKey.forceActiveFocus()
}
