/* What the Start menu's search found, in the order of rank.js. */
import QtQuick
import org.kde.plasma.components as PC3
import "rank.js" as Rank
import "names.js" as Names

Flickable {
    id: results
    required property var source        // KDE's search
    required property var meant         // the apps and pages that names.js knows for what was typed
    required property bool searching
    property string typed
    signal run(var model, int row)
    signal menuWanted(Item tile, var model, int row, var entry)

    readonly property var matches: searching && source?.count > 0 ? source.modelForRow(0) : null
    readonly property bool busy: matches?.querying ?? false
    // From the moment something is typed until the search has ended, what's here may still belong to the letters before.
    property bool old: false
    property bool wanted: false         // Enter was pressed meanwhile

    clip: true
    boundsBehavior: Flickable.StopAtBounds
    contentHeight: column.height
    /* A ListView left rows of the search before here for good, under the new ones, when answers came quickly on a slow computer.
       It could even crash. So these are plain rows: once made, they stay, and only what stands in them changes. */
    property var lines: []
    readonly property int count: lines.length
    property int currentIndex: 0
    readonly property Tile currentItem: rows.count > currentIndex && currentIndex < count ? rows.itemAt(currentIndex) : null
    component Found: QtObject {
        required property var model
        required property int index
        property var from: results.matches
        readonly property string name: model.display || ""
        readonly property string id: String(model.favoriteId || model.url || "").replace(/^.*[:\/]/, "")      // its file's name
        onNameChanged: results.again.restart()
    }
    component Everything: Instantiator {
        onObjectAdded: results.again.restart()
        onObjectRemoved: results.again.restart()
    }
    readonly property Instantiator all: Everything {        // each part of the search answers by itself, so it grows
        model: results.matches
        delegate: Found {}
    }
    property var called: []
    readonly property Instantiator known: Everything {
        model: results.meant
        delegate: Found { from: results.meant }
    }
    readonly property Timer again: Timer {
        interval: 15
        onTriggered: results.sort()
    }
    readonly property Timer ended: Timer {      // KDE begins 10 ms after a letter. So if it still rests now, that was the end
        interval: 40
        onTriggered: if (!results.busy) { results.old = false; results.go(); }
    }
    readonly property Timer patience: Timer {   // something slow is still looking: take what's here
        interval: 1500
        onTriggered: { results.old = false; results.go(); }
    }
    onBusyChanged: if (!busy) { ended.restart(); }
    onTypedChanged: {
        called = Names.called(typed, Qt.locale().uiLanguages[0]);
        meant.favorites = called.map(x => x.app);
        moved = false; wanted = false; old = true; patience.stop(); ended.restart(); currentIndex = 0; contentY = 0;
    }

    function sort() {
        again.stop();
        const found = [];
        for (let i = 0; i < known.count; ++i) found.push(known.objectAt(i));
        for (let i = 0; i < all.count; ++i) found.push(all.objectAt(i));
        const settings = i18nd("systemsettings", "System Settings"), at = currentItem?.entry;
        const offer = i18nd("plasma_runner_appstream", "Get %1…", "\n").split("\n");       // what the App Store could install
        lines = Rank.order(typed, found.map(x => ({
            name: x.name, note: x.model.description || "", icon: x.model.decoration, app: x.model.favoriteId || "", id: x.id,
            meant: x.from === meant, sure: x.from === meant && sure(x),
            setting: x.model.group === settings, page: String(x.model.url || "") !== "",
            store: !x.model.favoriteId && offer.length === 2 && x.name.startsWith(offer[0]) && x.name.endsWith(offer[1])
        }))).map(row => found[row]);
        while (places.count < count) places.append({ place: places.count });
        currentIndex = moved ? Math.max(0, lines.indexOf(at)) : 0;
        if (!moved) contentY = 0;
    }

    function sure(x) { return called.some(y => y.sure && y.app === x.id); }

    function open() {
        if (again.running) sort();
        // Quick fingers: what's on top is right if its name begins with what was typed. Otherwise the search ends first.
        if (moved || !old || currentItem?.entry && (Rank.begins(typed, currentItem.entry.name) || sure(currentItem.entry))) {
            currentItem?.opened();
        } else {
            wanted = true;
            patience.start();
        }
    }
    function go() {
        if (!wanted) return;
        wanted = false;
        patience.stop();
        if (again.running) sort();
        currentItem?.opened();
    }

    // Better matches can come in above the first ones. Stay on the best, until an arrow key is pressed.
    property bool moved: false
    function moveTo(row) {
        if (count === 0) return;
        moved = true;
        currentIndex = Math.max(0, Math.min(count - 1, row));
        contentY = Math.max(Math.min(contentY, currentItem.y), currentItem.y + currentItem.height - height);
    }
    function moveUp() { moveTo(currentIndex - 1); }
    function moveDown() { moveTo(currentIndex + 1); }

    Column {
        id: column
        width: results.width
        Repeater {
            id: rows
            model: ListModel { id: places }
            Tile {
                required property int index
                readonly property var entry: results.lines[index] ?? null
                visible: index < results.count
                width: results.width; height: index === 0 ? 64 : 46
                line: true; iconSize: index === 0 ? 40 : 24
                picture: entry?.model?.decoration
                title: entry?.name ?? ""
                note: entry?.model?.description || (entry?.id.startsWith("kcm_") ? i18nd("vatayana", "Settings") : "")
                chosen: index === results.currentIndex
                onOpened: if (entry) results.run(entry.from, entry.index)
                onMenuWanted: if (entry) results.menuWanted(this, entry.from, entry.index, entry.model)
            }
        }
    }
    PC3.ScrollBar.vertical: PC3.ScrollBar {}
}
