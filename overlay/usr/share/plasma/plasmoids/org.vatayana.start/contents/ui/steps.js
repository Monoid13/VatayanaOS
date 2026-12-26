.pragma library
/* The arrow keys in the Start menu. Pinned apps and all apps are two grids, one below the other, but the keys go through both as
   if they were one. A place is a number: first the pinned ones, then all the others. -1 is the search box. */
function step(at, way, pinned, others, columns) {
    const all = pinned + others;
    if (at >= all) at = all - 1;            // an app has gone
    if (at < 0) return way === "down" && all > 0 ? 0 : -1;
    if (way === "left") return Math.max(0, at - 1);
    if (way === "right") return Math.min(all - 1, at + 1);
    const start = at < pinned ? 0 : pinned, count = at < pinned ? pinned : others;
    const place = at - start, column = place % columns, line = Math.floor(place / columns), last = Math.floor((count - 1) / columns);
    if (way === "down") {
        if (line < last) return start + Math.min(place + columns, count - 1);
        return start === 0 && pinned > 0 && others > 0 ? pinned + Math.min(column, others - 1) : at;
    }
    if (line > 0) return at - columns;
    if (start === 0 || pinned === 0) return -1;
    return Math.min(Math.floor((pinned - 1) / columns) * columns + column, pinned - 1);
}
