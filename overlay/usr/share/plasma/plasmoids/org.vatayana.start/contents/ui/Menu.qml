/* The Start menu: search, the pinned apps with all others right below, and you and the power button at the bottom.
   All apps without the pinned ones, and recent files, are on pages of their own. */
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
import "steps.js" as Steps

PlasmaCore.Dialog {
    id: menu

    property Item source
    property Item button
    property bool justClosed: false
    property bool showRecent: false
    property bool showAll: false        // only the apps from A to Z, without the pinned ones
    property bool ready: false          // all the apps' pictures are made once and stay, a moment after signing in
    readonly property bool searching: search.text.trim() !== ""
    readonly property int gap: 12

    location: PlasmaCore.Types.Floating
    type: PlasmaCore.Dialog.AppletPopup
    flags: Qt.WindowStaysOnTopHint
    hideOnWindowDeactivate: true

    function turnTo(page) {             // "all", "recent", or nothing for the first one
        showAll = page === "all";
        showRecent = page === "recent";
        home.at = files.at = -1;
        home.contentY = 0;
        search.forceActiveFocus();
    }
    function open() {
        ready = true;
        search.text = "";
        turnTo("");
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

    readonly property Timer soon: Timer {
        interval: 9000      // when the desktop has settled
        running: true
        onTriggered: menu.ready = true
    }
    readonly property Timer closedTimer: Timer {
        interval: 250
        onTriggered: menu.justClosed = false
    }

    mainItem: FocusScope {
        id: body

        readonly property int roomForIt: Plasmoid.containment.screenGeometry.height - menu.button.height - 60
        // As much of it as the screen has room for: nine apps side by side, if it isn't very narrow.
        readonly property int roomBeside: Plasmoid.containment.screenGeometry.width - (Plasmoid.formFactor === PlasmaCore.Types.Vertical ? menu.button.width : 0) - 76
        readonly property int columns: Math.max(4, Math.min(9, Math.floor((roomBeside - 48) / 100)))
        width: columns * 100 + 48
        height: Math.min(900, roomForIt)
        focus: true

        LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true
        Keys.onEscapePressed: menu.searching ? search.text = "" : menu.showRecent || menu.showAll ? menu.turnTo("") : menu.close()

        //-- Search ------------------------------------------------------------------------------------
        Rectangle {
            id: searchBox
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
            height: 38
            radius: 19
            color: Kirigami.Theme.backgroundColor
            border { width: 1; color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.52) }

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
                onTextChanged: menu.source.found.query = text
                readonly property Item list: menu.searching ? results : menu.showRecent ? files : home
                function go(event, way) {
                    const before = way === "left" || way === "right";       // in the text, the cursor moves
                    event.accepted = !(before && (menu.searching || list.at < 0));
                    if (event.accepted) list.move(before && body.LayoutMirroring.enabled ? (way === "left" ? "right" : "left") : way);
                }
                Keys.onDownPressed: event => go(event, "down")
                Keys.onUpPressed: event => go(event, "up")
                Keys.onLeftPressed: event => go(event, "left")
                Keys.onRightPressed: event => go(event, "right")
                Keys.onReturnPressed: list === results ? results.open() : list.currentItem?.opened()
                Keys.onEnterPressed: list === results ? results.open() : list.currentItem?.opened()
            }
            PC3.Label {
                id: hint
                anchors.fill: search
                verticalAlignment: Text.AlignVCenter
                visible: search.text === ""
                text: i18nd("vatayana", "Search for apps, settings and files")
                font.pixelSize: 14
                opacity: 0.72
            }
        }

        //-- Pinned apps, and all of them from A to Z --------------------------------------------------------
        component Title: PC3.Label { height: 28; leftPadding: 12; rightPadding: 12; verticalAlignment: Text.AlignVCenter; font { pixelSize: 14; weight: Font.DemiBold } }
        component Pill: PC3.Button { implicitHeight: 28; font.pixelSize: 12; focusPolicy: Qt.TabFocus }

        Flickable {
            id: home
            anchors { left: parent.left; right: parent.right; top: searchBox.bottom; bottom: bottomBar.top; leftMargin: 24; rightMargin: 8; topMargin: 14; bottomMargin: 4 }
            visible: !menu.searching && !menu.showRecent
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            contentHeight: page.height

            property int at: -1             // the app the arrow keys are on
            readonly property int above: menu.showAll ? 0 : pinned.count        // how many pinned ones come first
            readonly property Tile currentItem: at < 0 ? null : at < above ? pinned.itemAt(at) : all.itemAt(at - above)
            function move(way) {
                at = Steps.step(at, way, above, all.count, body.columns);
                if (at < body.columns) { contentY = 0; return; }
                const top = currentItem.mapToItem(page, 0, 0).y;
                contentY = Math.max(Math.min(contentY, top - 36), top + currentItem.height - height);
            }

            Column {
                id: page
                x: body.LayoutMirroring.enabled ? home.width - width : 0        // beside the scroll bar
                width: body.columns * 100
                spacing: 4
                Item {
                    width: parent.width; height: 28
                    Title { anchors.left: parent.left; text: menu.showAll ? i18nd("vatayana", "All apps") : i18nd("vatayana", "Pinned") }
                    Row {
                        anchors { right: parent.right; rightMargin: 8 }
                        spacing: 8
                        Pill {
                            text: menu.showAll ? "‹  " + i18nd("vatayana", "Back") : i18nd("vatayana", "All apps") + "  ›"
                            onClicked: menu.turnTo(menu.showAll ? "" : "all")
                        }
                        Pill {
                            visible: !menu.showAll
                            text: i18nd("vatayana", "Recent files") + "  ›"
                            onClicked: menu.turnTo("recent")
                        }
                    }
                }
                Tiles {
                    id: pinned
                    visible: !menu.showAll
                    columns: body.columns
                    apps: menu.source.apps.favoritesModel
                    chosen: home.at
                    onOpened: row => menu.run(apps, row)
                    onMenuWanted: (tile, row, entry) => options.show(tile, apps, row, entry, true)
                }
                Title { visible: !menu.showAll; width: parent.width; height: 36; horizontalAlignment: Text.AlignLeft; text: i18nd("vatayana", "All apps") }
                Tiles {
                    id: all
                    columns: body.columns
                    apps: menu.ready ? menu.source.all : null
                    chosen: home.at - home.above
                    onOpened: row => menu.run(apps, row)
                    onMenuWanted: (tile, row, entry) => options.show(tile, apps, row, entry, true)
                }
            }
            PC3.ScrollBar.vertical: PC3.ScrollBar {}
        }

        //-- Recent files ------------------------------------------------------------------------------------
        Item {
            id: files
            anchors { fill: home; rightMargin: 16 }
            visible: menu.showRecent && !menu.searching

            readonly property int count: Math.min(recent.count, Math.floor((height - 36) / 54) * 2)      // as many as there's room for
            property int at: -1
            readonly property Tile currentItem: at < 0 ? null : recent.itemAt(at)
            function move(way) { at = Steps.step(at, way, count, 0, 2); }

            Title { anchors.left: parent.left; text: i18nd("vatayana", "Recent files") }
            Pill {
                anchors { right: parent.right; rightMargin: 8 }
                text: "‹  " + i18nd("vatayana", "Back")
                onClicked: menu.turnTo("")
            }
            PC3.Label {
                anchors { top: parent.top; topMargin: 42; left: parent.left; right: parent.right; leftMargin: 12; rightMargin: 12 }
                wrapMode: Text.Wrap
                horizontalAlignment: Text.AlignLeft
                visible: recent.count === 0
                text: i18nd("vatayana", "Files you open will show up here.")
                font.pixelSize: 13
                opacity: 0.65
            }
            Grid {
                y: 36
                columns: 2
                Repeater {
                    id: recent
                    model: menu.source.recent
                    Tile {
                        visible: index < files.count
                        width: Math.floor(files.width / 2); height: 54
                        line: true
                        picture: model.decoration
                        title: model.display || ""
                        note: model.description || ""
                        chosen: files.at === index
                        onOpened: menu.run(recent.model, index)
                        onMenuWanted: options.show(this, recent.model, index, model, false)
                    }
                }
            }
        }

        //-- What the search found -------------------------------------------------------------------------
        Item {
            anchors { fill: home; rightMargin: 16 }
            visible: menu.searching
            Title { anchors.left: parent.left; text: results.count > 0 ? i18nd("vatayana", "Best matches") : results.busy || results.old ? i18nd("vatayana", "Searching…") : i18nd("vatayana", "Nothing found") }
            Results {
                id: results
                anchors { fill: parent; topMargin: 36; bottomMargin: 6 }
                source: menu.source.found
                searching: menu.searching
                typed: search.text
                onRun: (model, row) => menu.run(model, row)
                onMenuWanted: (tile, model, row, entry) => options.show(tile, model, row, entry, true)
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
