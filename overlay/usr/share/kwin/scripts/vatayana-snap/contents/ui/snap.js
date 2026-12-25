/* What's decided about a snapped window. Nothing here needs KWin: tools/test-snap.py runs it. */
.pragma library

const MOST = 12;                    // previews at once

// The quarters of the screen a tile covers: 1 and 2 are above, 4 and 8 below. 0: not at the screen's edges.
function quarters(r) {
    const left = r.x < 0.01, right = r.x + r.width > 0.99, top = r.y < 0.01, bottom = r.y + r.height > 0.99;
    if (!(left || right) || !(top || bottom)) return 0;
    return (top ? (left ? 1 : 0) + (right ? 2 : 0) : 0) + (bottom ? (left ? 4 : 0) + (right ? 8 : 0) : 0);
}

// Where a window is snapped. null: it isn't, or it's in a tile of someone's own layout (own is the top of that).
function spot(tile, own) {
    if (!tile || !tile.parent || tile.parent.parent || tile.parent === own) return null;
    const covers = quarters(tile.relativeGeometry);
    return covers && covers !== 15 ? { root: tile.parent, covers: covers } : null;
}

// The one tile that is left over beside the snapped windows, or null
function freeTile(at, windows, desktop) {
    let left = 15 & ~at.covers;
    for (const w of windows) {
        if (w.deleted || w.minimized || !w.tile || w.tile.parent !== at.root || !here(w, desktop)) continue;
        left &= ~quarters(w.tile.relativeGeometry);
    }
    if (!left) return null;
    for (const tile of at.root.tiles) {
        if (quarters(tile.relativeGeometry) === left) return tile;
    }
    return null;
}

function here(w, desktop, activity) {
    return (w.onAllDesktops || w.desktops.includes(desktop)) && (!activity || !w.activities.length || w.activities.includes(activity));
}

// The windows to choose from, the last used first. windows is in the order they lie on each other.
function others(windows, snapped, desktop, activity) {
    const found = [];
    for (let i = windows.length - 1; i >= 0 && found.length < MOST; i--) {
        const w = windows[i];
        if (w !== snapped && !w.deleted && w.normalWindow && w.wantsInput && !w.transient && !w.skipTaskbar && !w.skipSwitcher
            && !w.fullScreen && w.moveable && w.resizeable && here(w, desktop, activity)) found.push(w);
    }
    return found;
}

// Did the person snap it just now? last: where it was before. from: where it was when they began to drag it.
function snappedNow(at, last, from, nearEdge) {
    if (!at) return false;
    if (last && last.covers === at.covers) return false;            // only moved to another screen, or nothing happened
    return !(from && from.root === at.root && from.covers === at.covers && !nearEdge);      // Esc while dragging
}

function nearEdge(point, area) {
    return point.x <= area.x + 21 || point.x >= area.x + area.width - 21;
}

function middle(r) { return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }

// The part of a tile that isn't under the taskbar, in whole pixels
function place(tile, area) {
    const x = Math.round(Math.max(tile.x, area.x)), y = Math.round(Math.max(tile.y, area.y));
    return { x: x, y: y, width: Math.round(Math.min(tile.x + tile.width, area.x + area.width)) - x,
             height: Math.round(Math.min(tile.y + tile.height, area.y + area.height)) - y };
}

function touches(a, b) {
    return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
}

// A message or the on-screen keyboard is there. The previews would lie above it.
function inTheWay(w, r) {
    return !w.deleted && !w.hidden && (w.notification || w.criticalNotification || w.inputMethod) && touches(w.frameGeometry, r);
}

// Columns and size of the previews: as big as they can be, and fewer when they'd be too small to know them.
function grid(count, width, height, caption) {
    for (let n = count; n > 0; n--) {
        let best = null;
        for (let columns = 1; columns <= n; columns++) {
            const w = Math.floor(Math.min(width / columns, 420)), h = Math.floor(Math.min(height / Math.ceil(n / columns), 300));
            const size = Math.min(w, (h - caption) * 1.6);
            if (!best || size >= best.size) best = { columns: columns, width: w, height: h, size: size, count: n };
        }
        if (best.size >= 110) return best;
    }
    return null;
}
