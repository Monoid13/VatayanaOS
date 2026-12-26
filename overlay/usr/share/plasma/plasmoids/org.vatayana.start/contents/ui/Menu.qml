/* The Start menu: search, pinned apps, recent files, and you and the power button at the bottom. */
import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQml
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.components as PC3
import org.kde.coreaddons as KCoreAddons
import org.kde.kirigami as Kirigami
import "rank.js" as Rank

PlasmaCore.Dialog {
    id: menu

    property Item source
    property Item button
    property bool justClosed: false
    property bool showAll: false
    readonly property bool searching: search.text.trim() !== ""
    readonly property int gap: 12

    location: PlasmaCore.Types.Floating
    type: PlasmaCore.Dialog.AppletPopup
    flags: Qt.WindowStaysOnTopHint
    hideOnWindowDeactivate: true

    function open() {
        showAll = false;
        search.text = "";
        pinned.positionViewAtBeginning();
        pinned.currentIndex = -1;
        source.recent.refresh();
        // In the middle above a middle button, at the edge above an edge button; below a bar at the top.
        const screen = Plasmoid.containment.screenGeometry;
        const at = button.mapToGlobal(0, 0);
        const w = body.width + margins.left + margins.right, h = body.height + margins.top + margins.bottom;
        const right = screen.x + screen.width - w - gap, bottom = screen.y + screen.height - h - gap;
        if (Plasmoid.formFactor === PlasmaCore.Types.Vertical) {        // beside a bar at the left or right
            x = Plasmoid.location === PlasmaCore.Types.RightEdge ? at.x - w - gap : at.x + button.width + gap;
            y = Math.max(screen.y + gap, Math.min(at.y, bottom));
        } else {
            const fromLeft = at.x - screen.x, fromRight = screen.width - fromLeft - button.width;
            x = fromLeft < screen.width / 5 ? screen.x + gap : fromRight < screen.width / 5 ? right : screen.x + Math.round((screen.width - w) / 2);
            y = Plasmoid.location === PlasmaCore.Types.TopEdge ? at.y + button.height + gap : at.y - h - gap;
        }
        visible = true;
        requestActivate();
        search.forceActiveFocus();
    }
    function close() { visible = false; }
    function toggle() { visible ? close() : open(); }
    function run(model, row, action, argument) {
        if (model.trigger(row, action || "", argument === undefined ? null : argument) !== false) {
            close();
        }
    }
    onVisibleChanged: if (!visible) { justClosed = true; closedTimer.restart(); }

    readonly property Timer closedTimer: Timer {
        interval: 250
        onTriggered: menu.justClosed = false
    }

    mainItem: FocusScope {
        id: body

        readonly property int roomForIt: Plasmoid.containment.screenGeometry.height - menu.button.height - 60
        width: 624
        height: Math.min(700, roomForIt)
        focus: true

        LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true
        Keys.onEscapePressed: menu.searching ? search.text = "" : menu.showAll ? menu.showAll = false : menu.close()

        //-- Search ------------------------------------------------------------------------------------
        Rectangle {
            id: searchBox
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
            height: 38
            radius: 19
            color: Kirigami.Theme.backgroundColor
            border { width: 1; color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.16) }

            Kirigami.Theme.inherit: false
            Kirigami.Theme.colorSet: Kirigami.Theme.View
            Kirigami.Icon {
                id: glass
                isMask: true
                color: Kirigami.Theme.textColor
                anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
                width: 16; height: 16
                source: "search"
                opacity: 0.8
            }
            TextInput {
                id: search
                anchors { left: glass.right; leftMargin: 10; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                focus: true
                clip: true
                selectByMouse: true
                color: Kirigami.Theme.textColor
                selectionColor: Kirigami.Theme.highlightColor
                selectedTextColor: Kirigami.Theme.highlightedTextColor
                font.pixelSize: 14
                Accessible.name: hint.text
                onTextChanged: { menu.source.found.query = text; results.moved = false; results.toTop(); }
                readonly property Item list: menu.searching ? results : menu.showAll ? everything : pinned
                Keys.onDownPressed: list === pinned && pinned.currentIndex < 0 ? pinned.currentIndex = 0 : list.moveDown()
                Keys.onUpPressed: list.moveUp()
                Keys.onLeftPressed: event => list === pinned && pinned.currentIndex >= 0 ? pinned.moveCurrentIndexLeft() : event.accepted = false
                Keys.onRightPressed: event => list === pinned && pinned.currentIndex >= 0 ? pinned.moveCurrentIndexRight() : event.accepted = false
                Keys.onReturnPressed: if (list.currentItem) { list.currentItem.opened(); }
                Keys.onEnterPressed: if (list.currentItem) { list.currentItem.opened(); }
            }
            PC3.Label {
                id: hint
                anchors.fill: search
                verticalAlignment: Text.AlignVCenter
                visible: search.text === ""
                text: i18nd("vatayana", "Search for apps, settings and files")
                font.pixelSize: 14
                opacity: 0.6
            }
        }

        //-- Pinned apps and recent files ----------------------------------------------------------------
        component Title: PC3.Label { anchors { left: parent.left; leftMargin: 12 } font { pixelSize: 14; weight: Font.DemiBold } }
        component Pill: PC3.Button { implicitHeight: 28; font.pixelSize: 12; focusPolicy: Qt.TabFocus }

        Item {
            id: home
            anchors { left: parent.left; right: parent.right; top: searchBox.bottom; bottom: bottomBar.top; leftMargin: 24; rightMargin: 24; topMargin: 18 }
            visible: !menu.searching && !menu.showAll

            Title { id: pinnedTitle; height: 28; verticalAlignment: Text.AlignVCenter; text: i18nd("vatayana", "Pinned") }
            Pill {
                anchors { right: parent.right; rightMargin: 8 }
                text: i18nd("vatayana", "All apps") + "  ›"
                onClicked: { menu.showAll = true; search.forceActiveFocus(); }
            }
            GridView {
                id: pinned
                anchors { left: parent.left; right: parent.right; top: pinnedTitle.bottom; topMargin: 8 }
                readonly property int rows: Math.max(1, Math.min(3, Math.floor((home.height - 130) / cellHeight)))
                height: rows * cellHeight
                cellWidth: Math.floor(width / 6)
                cellHeight: 86
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                currentIndex: -1
                keyNavigationEnabled: false
                model: menu.source.apps.favoritesModel
                function moveUp() { moveCurrentIndexUp(); }
                function moveDown() { moveCurrentIndexDown(); }
                delegate: Tile {
                    width: pinned.cellWidth; height: pinned.cellHeight
                    picture: model.decoration
                    title: model.display || ""
                    chosen: GridView.isCurrentItem
                    onOpened: menu.run(pinned.model, index)
                    onMenuWanted: options.show(this, pinned.model, index, model, true)
                }
                PC3.ScrollBar.vertical: PC3.ScrollBar {}
            }
            Title {
                id: recentTitle
                visible: files.visible
                anchors { top: pinned.bottom; topMargin: 10; left: parent.left; leftMargin: 12 }
                height: 28; verticalAlignment: Text.AlignVCenter
                text: i18nd("vatayana", "Recent files")
            }
            PC3.Label {
                anchors { top: recentTitle.bottom; topMargin: 6; left: parent.left; right: parent.right; leftMargin: 12; rightMargin: 12 }
                wrapMode: Text.Wrap
                visible: files.count === 0 && files.visible
                text: i18nd("vatayana", "Files you open will show up here.")
                font.pixelSize: 13
                opacity: 0.65
            }
            GridView {
                id: files
                anchors { left: parent.left; right: parent.right; top: recentTitle.bottom; topMargin: 4 }
                cellWidth: Math.floor(width / 2)
                cellHeight: 54
                readonly property int rows: Math.max(0, Math.min(3, Math.floor((home.height - y) / cellHeight)))
                height: rows * cellHeight
                visible: rows > 0
                clip: true
                interactive: false
                model: menu.source.recent
                delegate: Tile {
                    width: files.cellWidth; height: files.cellHeight
                    line: true
                    picture: model.decoration
                    title: model.display || ""
                    note: model.description || ""
                    onOpened: menu.run(files.model, index)
                    onMenuWanted: options.show(this, files.model, index, model, false)
                }
            }
        }

        //-- All apps, A to Z ----------------------------------------------------------------------------
        Item {
            anchors.fill: home
            visible: menu.showAll && !menu.searching
            Title { id: allTitle; height: 28; verticalAlignment: Text.AlignVCenter; text: i18nd("vatayana", "All apps") }
            Pill {
                anchors { right: parent.right; rightMargin: 8 }
                text: "‹  " + i18nd("vatayana", "Back")
                onClicked: { menu.showAll = false; search.forceActiveFocus(); }
            }
            ListView {
                id: everything
                anchors { fill: parent; topMargin: 36; bottomMargin: 6 }
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: menu.showAll && menu.source.apps.count > 0 ? menu.source.apps.modelForRow(0) : null
                section { property: "group"; criteria: ViewSection.FirstCharacter }
                section.delegate: PC3.Label {
                    width: everything.width; leftPadding: 18; rightPadding: 18; horizontalAlignment: Text.AlignLeft
                    height: 32; verticalAlignment: Text.AlignVCenter
                    text: section.toUpperCase()
                    font { pixelSize: 13; weight: Font.DemiBold }
                }
                function moveUp() { decrementCurrentIndex(); }
                function moveDown() { incrementCurrentIndex(); }
                delegate: Tile {
                    width: everything.width; height: 42
                    line: true; iconSize: 24
                    picture: model.decoration
                    title: model.display || ""
                    chosen: ListView.isCurrentItem
                    onOpened: menu.run(everything.model, index)
                    onMenuWanted: options.show(this, everything.model, index, model, true)
                }
                PC3.ScrollBar.vertical: PC3.ScrollBar {}
            }
        }

        //-- What the search found -------------------------------------------------------------------------
        Item {
            anchors.fill: home
            visible: menu.searching
            Title { height: 28; verticalAlignment: Text.AlignVCenter; text: results.count > 0 ? i18nd("vatayana", "Best matches") : menu.source.found.querying ? i18nd("vatayana", "Searching…") : i18nd("vatayana", "Nothing found") }
            ListView {
                id: results
                anchors { fill: parent; topMargin: 36; bottomMargin: 6 }
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: []
                readonly property Instantiator all: Instantiator {      // as KDE gives it. Each part of the search answers by itself, so it grows
                    model: menu.searching && menu.source.found.count > 0 ? menu.source.found.modelForRow(0) : null
                    delegate: QtObject {
                        required property var model
                        required property int index
                        readonly property string name: model.display || ""
                        onNameChanged: results.again.restart()
                    }
                    onObjectAdded: results.again.restart()
                    onObjectRemoved: results.again.restart()
                }
                readonly property Timer again: Timer {
                    interval: 15
                    onTriggered: {
                        const found = [];
                        for (let i = 0; i < results.all.count; ++i) found.push(results.all.objectAt(i));
                        const settings = i18nd("systemsettings", "System Settings"), at = results.currentItem?.modelData;
                        const offer = i18nd("plasma_runner_appstream", "Get %1…", "\n").split("\n");       // what the App Store could install
                        results.model = Rank.order(search.text, found.map(x => ({
                            name: x.name, note: x.model.description || "", icon: x.model.decoration, app: x.model.favoriteId || "",
                            setting: x.model.group === settings, page: String(x.model.url || "") !== "",
                            store: !x.model.favoriteId && offer.length === 2 && x.name.startsWith(offer[0]) && x.name.endsWith(offer[1])
                        }))).map(row => found[row]);
                        if (results.moved) results.currentIndex = Math.max(0, results.model.indexOf(at));
                    }
                }
                // Better matches can come in above the first ones. Stay on the best, until an arrow key is pressed.
                property bool moved: false
                function toTop() { if (!moved && count > 0) { currentIndex = 0; positionViewAtBeginning(); } }
                onCountChanged: Qt.callLater(toTop)
                onCurrentIndexChanged: if (!moved && currentIndex !== 0) { Qt.callLater(toTop); }
                function moveUp() { moved = true; decrementCurrentIndex(); }
                function moveDown() { moved = true; incrementCurrentIndex(); }
                delegate: Tile {
                    width: results.width; height: index === 0 ? 64 : 46
                    line: true; iconSize: index === 0 ? 40 : 24
                    required property var modelData
                    required property int index
                    picture: modelData?.model?.decoration
                    title: modelData?.name ?? ""
                    note: modelData?.model?.description ?? ""
                    chosen: ListView.isCurrentItem
                    onOpened: if (modelData) menu.run(results.all.model, modelData.index)
                    onMenuWanted: if (modelData) options.show(this, results.all.model, modelData.index, modelData.model, true)
                }
                PC3.ScrollBar.vertical: PC3.ScrollBar {}
            }
        }

        //-- You, and the power button ---------------------------------------------------------------------
        Item {
            id: bottomBar
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 58
            Rectangle { width: parent.width; height: 1; color: Kirigami.Theme.textColor; opacity: 0.1 }

            KCoreAddons.KUser { id: person }
            MouseArea {
                id: you
                anchors { left: parent.left; leftMargin: 28; verticalCenter: parent.verticalCenter }
                width: faceRow.width + 20; height: 42
                hoverEnabled: true
                activeFocusOnTab: true
                Accessible.name: name.text
                Accessible.role: Accessible.Button
                Accessible.onPressAction: you.clicked(null)
                Keys.onReturnPressed: you.clicked(null)
                Keys.onEnterPressed: you.clicked(null)
                Keys.onSpacePressed: you.clicked(null)
                onClicked: { menu.source.openSettings("kcm_users"); menu.close(); }
                Rectangle { anchors.fill: parent; radius: 6; color: Kirigami.Theme.textColor; opacity: you.containsMouse || you.activeFocus ? 0.08 : 0 }
                Row {
                    id: faceRow
                    x: 10; anchors.verticalCenter: parent.verticalCenter
                    spacing: 12
                    Rectangle {
                        width: 30; height: 30; radius: 15
                        color: Kirigami.Theme.highlightColor
                        PC3.Label {
                            anchors.centerIn: parent
                            text: name.text.charAt(0).toUpperCase()
                            color: Kirigami.Theme.highlightedTextColor
                            font { pixelSize: 14; weight: Font.DemiBold }
                        }
                    }
                    PC3.Label { id: name; anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, bottomBar.width - 200); elide: Text.ElideRight; textFormat: Text.PlainText; text: person.fullName || person.loginName; font.pixelSize: 13 }
                }
            }
            MouseArea {
                id: powerButton
                anchors { right: parent.right; rightMargin: 28; verticalCenter: parent.verticalCenter }
                width: 42; height: 42
                hoverEnabled: true
                Accessible.name: i18nd("vatayana", "Power")
                Accessible.role: Accessible.ButtonMenu
                activeFocusOnTab: true
                Accessible.onPressAction: powerButton.clicked(null)
                Keys.onReturnPressed: powerButton.clicked(null)
                Keys.onEnterPressed: powerButton.clicked(null)
                Keys.onSpacePressed: powerButton.clicked(null)
                onClicked: powerMenu.openRelative()
                Rectangle { anchors.fill: parent; radius: 6; color: Kirigami.Theme.textColor; opacity: powerButton.containsMouse || powerButton.activeFocus ? 0.08 : 0 }
                Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: "system-shutdown-symbolic"; isMask: true; color: Kirigami.Theme.textColor }
            }
            PlasmaExtras.Menu {
                id: powerMenu
                visualParent: powerButton
                placement: PlasmaExtras.Menu.TopPosedLeftAlignedPopup
            }
            Instantiator {
                model: menu.source.power
                delegate: PlasmaExtras.MenuItem {
                    text: model.display
                    icon: model.decoration
                    onClicked: menu.run(menu.source.power, index)
                }
                onObjectAdded: (index, object) => powerMenu.addMenuItem(object)
                onObjectRemoved: (index, object) => powerMenu.removeMenuItem(object)
            }
        }

        //-- Right-click -----------------------------------------------------------------------------------
        PlasmaExtras.Menu {
            id: options

            function item(text, icon, act) {
                const made = maker.createObject(options, {"text": text, "icon": icon});
                made.clicked.connect(act);
                addMenuItem(made);
            }
            function show(tile, model, row, entry, canPin) {
                clearMenuItems();
                visualParent = tile;
                const pins = menu.source.apps.favoritesModel, id = entry.favoriteId || "";
                item(i18nd("vatayana", "Open"), "document-open", () => menu.run(model, row));
                if (canPin && id !== "" && pins.isFavorite(id)) {
                    if (model === pins && row > 0) {
                        item(i18nd("vatayana", "Move to front"), "go-first", () => pins.moveRow(row, 0));
                    }
                    item(i18nd("vatayana", "Unpin from Start"), "window-unpin", () => pins.removeFavorite(id));
                } else if (canPin && id !== "") {
                    item(i18nd("vatayana", "Pin to Start"), "window-pin", () => pins.addFavorite(id, 0));
                }
                // What the app itself offers, such as a new private window, and adding it to the taskbar.
                for (const extra of (entry.hasActionList ? entry.actionList : [])) {
                    if (extra.text && extra.type !== "title" && extra.type !== "separator" && extra.actionId !== "addToPanel") {
                        item(extra.actionId === "addToTaskManager" ? i18nd("vatayana", "Pin to taskbar") : extra.text, extra.icon || "", () => menu.run(model, row, extra.actionId, extra.actionArgument));
                    }
                }
                open(tile.mouseX, tile.mouseY);
            }
        }
        Component { id: maker; PlasmaExtras.MenuItem {} }
    }
}
