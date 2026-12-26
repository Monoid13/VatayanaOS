.pragma library
/* The order of what the Start menu's search found. KDE puts every app before every setting, so "wallpaper" gave three apps first.
   Here a name that's just what was typed comes first, then names that start with it, then names and descriptions with a word
   that does. Within those, KDE's order stays: it knows what's opened often. */

function plain(text) { return String(text || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }

function starts(text, words) {       // each word that was typed begins one there
    const there = text.split(/[\s.,;:!?'"“”()&\/\\-]+/);
    return words.every(word => there.some(x => x.startsWith(word)));
}

function begins(query, name) { return plain(query).trim() !== "" && plain(name).startsWith(plain(query).trim()); }

/* found: [{ name, note, icon, app: its id if it's an app, setting: is it a page in Settings, page: does that have a file of its own,
   store: is it an app that could be installed, id: its file's name, meant: is it from names.js, sure: was its whole name typed }].
   Gives back which ones to show, in order. */
function order(query, found) {
    const wanted = plain(query).trim(), words = wanted.split(/\s+/);
    // Eight of Vatayana's apps are pages in Settings as well. One is enough: they open the same.
    const apps = new Set(found.filter(x => x.app && typeof x.icon === "string").map(x => x.icon));
    const meant = new Set(found.filter(x => x.meant).map(x => x.id));
    const seen = new Set();
    function rank(x) { return x.sure ? -1 : x.meant ? Math.min(1.5, place(x)) : place(x); }
    function place(x) {
        if (!x.app && !x.setting) return 4;
        const name = plain(x.name);
        return name === wanted ? 0 : name.startsWith(wanted) ? 1 : starts(name, words) ? 2 : starts(plain(x.note), words) ? 3 : 4;
    }
    return found.map((x, row) => ({ x: x, row: row, rank: rank(x) })).filter(one => {
        const x = one.x, same = x.name + "\n" + x.note;
        if (!x.meant && meant.has(x.id)) return false;                  // KDE found the same
        if (x.store && !starts(plain(x.name), words)) return false;     // the App Store offers something for nearly everything, even for 12*7
        if (x.setting && !x.page && apps.has(x.icon) || (x.app || x.setting) && seen.has(same)) return false;
        if (x.app || x.setting) seen.add(same);
        return true;
    }).sort((a, b) => a.rank - b.rank || a.row - b.row).map(one => one.row);
}
