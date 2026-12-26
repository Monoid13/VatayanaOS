/* The Start menu's apps side by side: the pinned ones, or all of them. */
import QtQuick

Grid {      // no GridView: that one can leave old tiles under the new ones when the list changes quickly
    id: tiles

    property alias apps: each.model
    readonly property alias count: each.count
    property int chosen: -1             // picked with the arrow keys
    signal opened(int row)
    signal menuWanted(Item tile, int row, var entry)
    function itemAt(row) { return each.itemAt(row); }

    Repeater {
        id: each
        Tile {
            width: 100; height: 84
            picture: model.decoration
            title: model.display || ""
            chosen: tiles.chosen === index
            onOpened: tiles.opened(index)
            onMenuWanted: tiles.menuWanted(this, index, model)
        }
    }
}
