/* The sign-in screen. First the sea under a golden sky with the time; a click or any key brings up the password. */
import QtQuick
import QtQml
import QtQuick.Controls
import QtQuick.Window
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import "Words.js" as Words      // made by tools/translate.py

Item {
    id: root
    width: 1280; height: 800

    function tr(text) { return Words.find(text, Qt.locale().name); }
    property bool covered: true
    property int session: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property int person: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
    readonly property bool typeName: people.count === 0 || otherPerson
    property bool otherPerson: false
    readonly property var who: people.count > 0 && people.itemAt(person) ? people.itemAt(person) : null
    property string trouble: ""
    property bool busy: false
    property bool pinOff: false

    function uncover() { covered = false; (typeName ? nameBox : password).forceActiveFocus(); }
    function signIn() {
        if (busy) { return; }
        trouble = "";
        pinOff = false;
        busy = true;
        sddm.login(typeName ? nameBox.text : who.login, password.text, session);
    }
    function choose(index) {
        person = index; otherPerson = false; trouble = ""; password.text = ""; password.forceActiveFocus();
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false;
            root.covered = false;
            root.trouble = root.pinOff ? root.tr("Your PIN is off after too many wrong tries. Use your password.") : root.tr("That isn't right. Try again.");
            password.text = "";
            password.forceActiveFocus();
            shake.restart();
        }
        function onInformationMessage(message) { if (/PIN_OFF/.test(message)) { root.pinOff = true; } else { root.trouble = message; } }      // "Place your finger on the reader"
        function onLoginSucceeded() { goodbye.start(); }
    }

    //-- Behind everything ----------------------------------------------------------------------------------
    Rectangle { anchors.fill: parent; color: "#0b1c2a" }
    Image {
        id: sea
        anchors.fill: parent
        source: config.background
        sourceSize: Qt.size(Math.max(root.width, 1280), 0)
        fillMode: Image.PreserveAspectCrop
        visible: blurred.opacity < 1
    }
    FastBlur {
        id: blurred
        anchors.fill: parent
        source: sea
        radius: 64
        cached: true        // worked out once, not for every picture: much lighter without a graphics chip
        opacity: root.covered ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 260 } }
    }
    Rectangle {
        anchors.fill: parent
        color: "#07131d"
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
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round(parent.height * 0.13) - padding
            // The shadow is only as big as the words, and made again only when they change. Over the whole screen, it
            // took most of the time for each picture.
            padding: 30
            width: Math.ceil(implicitWidth); height: Math.ceil(implicitHeight)      // whole pixels keep it sharp
            layer.enabled: true
            layer.effect: DropShadow { radius: 14; samples: 29; color: "#80000000"; verticalOffset: 1; cached: true }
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
            const letter = event.text.length === 1 && event.text >= "!" && event.key !== Qt.Key_Delete ? event.text : "";
            root.uncover();
            if (letter) { (root.typeName ? nameBox : password).insert(0, letter); }
            event.accepted = true;
        }
    }

    //-- Signing in ----------------------------------------------------------------------------------------------
    component Box: TextField {
        id: field
        width: 296; height: 38
        leftPadding: 14; rightPadding: 14
        color: "white"
        placeholderTextColor: "#c8ffffff"
        selectionColor: "#a66a00"
        selectedTextColor: "white"
        font.pixelSize: 14
        verticalAlignment: TextInput.AlignVCenter
        selectByMouse: true
        background: Rectangle {
            radius: 6
            color: field.activeFocus ? "#a007131d" : "#5a07131d"
            border { width: 1; color: "#66ffffff" }
            Rectangle {
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
                height: 2; radius: 1
                color: field.activeFocus ? "#ffd27a" : "#88ffffff"
            }
        }
    }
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
        ToolTip.visible: containsMouse && !powerMenu.visible && !sessionMenu.visible
        ToolTip.delay: 600
        ToolTip.text: label
    }

    Item {
        id: form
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
                visible: !screenKeys.visible        // makes room for the on-screen keyboard
                picture: !root.typeName && root.who ? root.who.picture : ""
                name: !root.typeName && root.who ? root.who.shownName : nameBox.text
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !root.typeName
                text: root.who ? root.who.shownName : ""
                width: Math.min(implicitWidth, root.width - 48)
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: "white"
                font { pixelSize: 28; weight: Font.DemiBold }
            }
            Box {
                id: nameBox
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.typeName
                placeholderText: root.tr("User name")
                KeyNavigation.tab: password
                onAccepted: password.forceActiveFocus()
            }
            Box {
                id: password
                anchors.horizontalCenter: parent.horizontalCenter
                placeholderText: root.tr("Password or PIN")
                echoMode: eye.pressed ? TextInput.Normal : TextInput.Password
                passwordCharacter: "●"
                // A change here, once the on-screen keyboard is up, tells it that this is a password: no capital first letter.
                inputMethodHints: Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText | (screenKeys.visible ? Qt.ImhPreferLatin : 0)
                rightPadding: 76
                enabled: !root.busy
                onAccepted: root.signIn()
                Keys.onEscapePressed: { text = ""; root.covered = true; if (screenKeys.item) { screenKeys.item.putAway(); } anyKey.forceActiveFocus(); }

                MouseArea {
                    id: eye
                    anchors { right: go.left; verticalCenter: parent.verticalCenter }
                    width: 34; height: 32
                    visible: password.text !== ""
                    cursorShape: Qt.ArrowCursor
                    Accessible.name: root.tr("Show the password while held")
                    Kirigami.Icon { anchors.centerIn: parent; width: 16; height: 16; source: "view-visible"; color: "white"; isMask: true }
                }
                MouseArea {
                    id: go
                    anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter }
                    width: 36; height: 32
                    hoverEnabled: true
                    cursorShape: Qt.ArrowCursor
                    Accessible.name: root.tr("Sign in")
                    Accessible.role: Accessible.Button
                    onClicked: root.signIn()
                    Rectangle { anchors.fill: parent; radius: 4; color: "white"; opacity: go.containsMouse ? 0.22 : 0 }
                    Text { anchors.centerIn: parent; text: root.busy ? "…" : "→"; color: "white"; font.pixelSize: 18 }
                }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(implicitWidth, root.width - 48)
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                textFormat: Text.PlainText
                text: root.trouble !== "" ? root.trouble : caps.item && caps.item.locked ? root.tr("Caps Lock is on") : " "
                color: "white"
                font.pixelSize: 14
            }
        }

        // Everyone who has an account here, bottom left.
        Column {
            anchors { left: parent.left; bottom: parent.bottom; margins: 24 }
            visible: !screenKeys.visible
            Repeater {
                id: people
                model: userModel
                delegate: MouseArea {
                    id: entry
                    readonly property string login: model.name
                    readonly property string shownName: model.realName || model.name
                    readonly property string picture: model.icon || ""
                    readonly property bool current: index === root.person && !root.otherPerson
                    width: 240; height: people.count > 1 ? 56 : 0
                    visible: people.count > 1
                    hoverEnabled: true
                    activeFocusOnTab: true
                    Accessible.name: shownName
                    Accessible.role: Accessible.Button
                    Accessible.onPressAction: root.choose(index)
                    Keys.onReturnPressed: root.choose(index)
                    Keys.onEnterPressed: root.choose(index)
                    Keys.onSpacePressed: root.choose(index)
                    onClicked: root.choose(index)
                    Rectangle { anchors { fill: parent; margins: 2 } radius: 6; color: entry.current ? "#c08a2c" : "white"; opacity: entry.current ? 0.75 : entry.containsMouse || entry.activeFocus ? 0.18 : 0; border.width: entry.activeFocus ? 1 : 0; border.color: "white" }
                    Face { x: 10; anchors.verticalCenter: parent.verticalCenter; width: 38; height: 38; picture: entry.picture; name: entry.shownName }
                    Text {
                        anchors { left: parent.left; leftMargin: 60; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        text: entry.shownName; textFormat: Text.PlainText; elide: Text.ElideRight; color: "white"; font.pixelSize: 14
                    }
                }
            }
        }

        Row {
            anchors { right: parent.right; bottom: parent.bottom; margins: 24 }
            visible: !screenKeys.visible
            spacing: 6
            MouseArea {
                visible: root.keys && root.keys.layouts.length > 1
                width: 52; height: 44
                hoverEnabled: true
                Accessible.name: root.tr("Keyboard language")
                Accessible.role: Accessible.Button
                onClicked: { root.keys.currentLayout = (root.keys.currentLayout + 1) % root.keys.layouts.length; password.forceActiveFocus(); }
                Rectangle { anchors.fill: parent; radius: 6; color: "white"; opacity: parent.containsMouse ? 0.2 : 0 }
                Text {
                    anchors.centerIn: parent
                    text: parent.visible ? root.keys.layouts[root.keys.currentLayout].shortName.toUpperCase() : ""
                    color: "white"; font { pixelSize: 14; weight: Font.DemiBold }
                }
            }
            Corner { icon: "input-keyboard-symbolic"; label: root.tr("On-screen keyboard"); visible: screenKeys.status === Loader.Ready; onClicked: { password.forceActiveFocus(); screenKeys.item.show(); } }
            Corner {
                icon: "video-display-symbolic"; label: root.tr("Kind of desktop")
                visible: sessions.count > 1
                onClicked: sessionMenu.open()
                Menu {
                    id: sessionMenu
                    x: parent.width - width; y: -height - 6      // above the button, never under the pointer
                    Instantiator {
                        id: sessions
                        model: sessionModel
                        delegate: MenuItem { text: model.name; checkable: true; checked: index === root.session; onTriggered: root.session = index }
                        onObjectAdded: (index, object) => sessionMenu.insertItem(index, object)
                        onObjectRemoved: (index, object) => sessionMenu.removeItem(object)
                    }
                }
            }
            Corner {
                icon: "system-shutdown-symbolic"; label: root.tr("Power")
                onClicked: powerMenu.open()
                Menu {
                    id: powerMenu
                    x: parent.width - width; y: -height - 6
                    MenuItem { text: root.tr("Sleep"); enabled: sddm.canSuspend; onTriggered: sddm.suspend() }
                    MenuItem { text: root.tr("Shut down"); enabled: sddm.canPowerOff; onTriggered: sddm.powerOff() }
                    MenuItem { text: root.tr("Restart"); enabled: sddm.canReboot; onTriggered: sddm.reboot() }
                }
            }
        }
    }
    // SDDM's own object for the real keyboard: which language it types.
    readonly property var keys: typeof keyboard !== "undefined" ? keyboard : null

    // In separate files, so that signing in still works if they're missing.
    Loader { id: caps; source: "Caps.qml" }
    Loader {
        id: screenKeys
        source: "Keys.qml"
        width: Math.min(parent.width, 1100)
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        visible: !root.covered && status === Loader.Ready && item.shown
        height: visible ? item.height : 0
    }

    Rectangle {
        id: curtain
        anchors.fill: parent
        color: "black"
        opacity: 0
        NumberAnimation on opacity { id: goodbye; running: false; to: 1; duration: 250 }
    }
    Component.onCompleted: anyKey.forceActiveFocus()
}
