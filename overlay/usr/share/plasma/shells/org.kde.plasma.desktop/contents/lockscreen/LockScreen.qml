/* The lock screen: the same as the sign-in screen, for the person who is already signed in.
   First the picture with the time; a click or any key brings up the password. */
import QtQuick
import QtQuick.Controls
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.components as Workspace
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator
import org.kde.plasma.private.sessions

Item {
    id: root
    implicitWidth: 1280; implicitHeight: 800

    // Plasma sets and calls these
    property bool debug: false
    property string notification
    signal clearPassword()
    signal notificationRepeated()
    property bool viewVisible: false
    property bool locked: false         // for the first seconds, moving the mouse still opens it, and nothing is asked
    onLockedChanged: if (locked) { listen(); }
    property bool suspendToRamSupported: false
    property bool suspendToDiskSupported: false
    signal suspendToDisk()
    signal suspendToRam()

    property bool covered: true
    property bool busy: false
    property bool open: false
    property bool pinOff: false

    // Asks for a finger, too, if there's a reader. Once that has stopped listening, it only starts again together with
    // the question for the password. So that question is called off, and asked again when it has gone.
    property bool fingerAsked: false
    property bool fingerGone: false
    property bool callingOff: false
    property bool asked: false          // Plasma is waiting for the password
    property bool early: false          // Enter was pressed before that
    function listen() {
        if (busy || open) { return; }
        if (fingerGone) { fingerGone = false; callingOff = true; asked = false; authenticator.stopAuthenticating(); } else { authenticator.startAuthenticating(); }
    }
    function ready() { busy = false; if (!covered) { password.forceActiveFocus(); } }      // it's waiting for a password
    function uncover() {
        covered = false;
        notification = "";
        password.forceActiveFocus();
        listen();
    }
    function cover() {
        if (early) { early = false; busy = false; }
        password.text = "";
        covered = true;
        if (screenKeys.item) { screenKeys.item.putAway(); }
        anyKey.forceActiveFocus();
        listen();
    }
    function leave() { if (screenKeys.item) { screenKeys.item.putAway(); } Qt.quit(); }
    function unlock() {
        if (open) { leave(); return; }
        if (busy) { return; }
        busy = true;
        pinOff = false;
        notification = "";
        if (asked) { callingOff = false; answer(); } else { early = true; if (!again.running) { again.start(); } }
    }
    function answer() { asked = false; early = false; again.stop(); authenticator.respond(password.text); }
    onClearPassword: password.text = ""

    Connections {
        target: authenticator
        // The PIN and the password each ask, so calling off can take two goes.
        function onPromptForSecretChanged() {
            if (root.callingOff) { authenticator.cancel(); return; }
            root.asked = true;
            if (root.early) { root.answer(); } else { root.ready(); }
        }
        function onPromptChanged() { root.notification = authenticator.prompt; root.asked = true; root.ready(); }
        function onInfoMessageChanged() { if (/PIN_OFF/.test(authenticator.infoMessage)) { root.pinOff = true; } else { root.notification = authenticator.infoMessage; } }
        function onErrorMessageChanged() { root.notification = authenticator.errorMessage; }
        function onNoninteractiveInfo(kind, from) {      // "Place your finger on the reader"
            if (kind === 1) { root.fingerAsked = true; }
            if (from.infoMessage !== i18nd("fprintd", "Verification timed out")) { root.notification = from.infoMessage; }
        }
        function onNoninteractiveError(kind, from) { root.notification = from.errorMessage; }
        function onFailed(kind) {
            if (kind !== 0) {               // a finger wasn't recognised: the password still works
                if (kind === 1 && root.fingerAsked) { root.fingerGone = true; }
                return;
            }
            root.asked = false;
            if (!root.busy || root.early) {     // called off, or it was typed on another screen
                if (root.callingOff) { root.callingOff = false; authenticator.startAuthenticating(); } else { again.restart(); }
                return;
            }
            root.notification = root.pinOff ? i18nd("vatayana", "Your PIN is off after too many wrong tries. Use your password.") : i18nd("vatayana", "That isn't right. Try again.");
            password.text = "";
            shake.restart();
            again.restart();
        }
        function onSucceeded() {
            if (authenticator.hadPrompt) { root.leave(); } else { root.open = true; root.busy = false; }
        }
    }
    Timer { id: again; interval: 3000; onTriggered: { if (!root.early) { root.busy = false; } root.fingerGone = false; authenticator.startAuthenticating(); } }
    Timer { id: fadeoutTimer }       // KDE's MediaControls.qml stops this when one of its buttons is clicked
    Timer {     // nobody is typing: go back to the time
        id: idle
        interval: screenKeys.item && screenKeys.item.used ? 60000 : 20000
        running: !root.covered && password.text === "" && !root.busy && !screenKeys.visible
        onTriggered: root.cover()
    }
    SessionManagement { id: sessions; onAboutToSuspend: root.cover() }
    KeyboardIndicator.KeyState { id: capsLock; key: Qt.Key_CapsLock }

    //-- Behind everything: the person's own lock screen picture, which Plasma provides ---------------------
    FastBlur {
        anchors.fill: parent
        source: wallpaper
        radius: 64
        cached: true        // worked out once, not for every picture: much lighter without a graphics chip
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
    MouseArea {     // under the music buttons, so that they can be clicked
        anchors.fill: parent
        enabled: root.covered
        onClicked: root.uncover()
        onWheel: root.uncover()
    }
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
        // The shadows are only as big as what they belong to, and made again only when that changes. Over the whole
        // screen, one took most of the time for each picture.
        component Shadow: DropShadow { radius: 14; samples: 29; color: "#80000000"; verticalOffset: 1; cached: true }
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round(parent.height * 0.13) - padding
            padding: 30
            width: Math.ceil(implicitWidth); height: Math.ceil(implicitHeight)      // whole pixels keep it sharp
            layer.enabled: true
            layer.effect: Shadow {}
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(cover.now, /ap/i.test(Qt.locale().timeFormat(Locale.ShortFormat)) ? "h:mm ap" : "HH:mm").replace(/[^0-9:]/g, "")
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
        Item {      // what's playing, with pause and skip
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 30 }
            width: 480; height: Math.ceil(music.height) + 60
            layer.enabled: music.item !== null && music.item.visible
            layer.effect: Shadow {}
            Loader {
                id: music
                anchors.centerIn: parent
                width: 420; height: item ? item.implicitHeight : 0
                active: typeof config === "undefined" || config.showMediaControls !== false
                source: "MediaControls.qml"
                Kirigami.Theme.inherit: false       // white on the picture, with light colours too
                Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
            }
        }
    }
    Item {
        id: anyKey
        focus: true
        Keys.onPressed: event => {
            if (!root.covered) { return; }
            // If someone starts typing their password straight away, keep the first letter.
            const letter = event.text.length === 1 && event.text >= "!" && event.key !== Qt.Key_Delete ? event.text : "";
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
        Accessible.onPressAction: corner.clicked(null)
        Keys.onReturnPressed: corner.clicked(null)
        Keys.onEnterPressed: corner.clicked(null)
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
                width: Math.min(implicitWidth, root.width - 48)
                textFormat: Text.PlainText
                elide: Text.ElideRight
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
                // A change here, once the on-screen keyboard is up, tells it that this is a password: no capital first letter.
                inputMethodHints: Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText | (screenKeys.visible ? Qt.ImhPreferLatin : 0)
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
                    : capsLock.locked ? i18nd("vatayana", "Caps Lock is on") : " "
                width: Math.min(implicitWidth, root.width - 48)
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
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
                id: language
                visible: layouts.hasMultipleKeyboardLayouts
                width: 52; height: 44
                hoverEnabled: true
                activeFocusOnTab: true
                Accessible.name: i18nd("vatayana", "Keyboard language")
                Accessible.role: Accessible.Button
                Accessible.onPressAction: language.clicked(null)
                Keys.onReturnPressed: language.clicked(null)
                Keys.onEnterPressed: language.clicked(null)
                Keys.onSpacePressed: language.clicked(null)
                onClicked: { layouts.keyboardLayout.switchToNextLayout(); password.forceActiveFocus(); }
                Rectangle { anchors.fill: parent; radius: 6; color: "white"; opacity: language.containsMouse || language.activeFocus ? 0.2 : 0 }
                Workspace.KeyboardLayoutSwitcher { id: layouts; anchors.fill: parent; acceptedButtons: Qt.NoButton }
                Text { anchors.centerIn: parent; text: layouts.layoutNames.shortName.toUpperCase(); color: "white"; font { pixelSize: 14; weight: Font.DemiBold } }
            }
            Corner {
                icon: "input-keyboard-symbolic"; label: i18nd("vatayana", "On-screen keyboard")
                visible: screenKeys.status === Loader.Ready
                onClicked: { idle.restart(); password.forceActiveFocus(); screenKeys.item.show(); }
            }
            Corner {
                icon: "system-switch-user-symbolic"; label: i18nd("vatayana", "Another person")
                visible: sessions.canSwitchUser
                onClicked: sessions.switchUser()
            }
            Corner {
                icon: "system-suspend-symbolic"; label: i18nd("vatayana", "Sleep")
                visible: root.suspendToRamSupported
                onClicked: { root.callingOff = !root.busy; root.suspendToRam(); }       // Plasma takes back its question
            }
        }
    }

    Loader {
        id: screenKeys
        source: "Keys.qml"
        width: Math.min(parent.width, 1100)
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        visible: !root.covered && status === Loader.Ready && item.shown
        height: visible ? item.height : 0
    }
    Binding { target: screenKeys.item; property: "allowed"; value: !root.covered; when: screenKeys.item !== null }
    Component.onCompleted: { anyKey.forceActiveFocus(); listen(); }
}
