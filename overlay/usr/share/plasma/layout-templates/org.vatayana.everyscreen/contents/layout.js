// The taskbar on every screen, as Windows has it. Welcome > Look switches it, and KWin's script vatayana-keys runs this
// again when a screen or a taskbar comes. It can run any number of times: it only adds what's missing.
// An extra taskbar is a copy of the main one without the notification area. It has a mark, so only our own are taken away.

function has(panel, kinds) {
    return panel.widgets().some(function (w) { return kinds.indexOf(w.type) >= 0; });
}
function setting(thing, group, key, otherwise) {
    thing.currentConfigGroup = group;
    var value = thing.readConfig(key, otherwise);
    thing.currentConfigGroup = [];
    return value;
}
function isTaskbar(panel) {
    return has(panel, ["org.vatayana.start", "org.kde.plasma.icontasks", "org.kde.plasma.taskmanager"]);
}
// KDE keeps the panels of a screen that's unplugged for when it comes back, and remembers which one it was.
function screenOf(panel) {
    return panel.screen >= 0 ? panel.screen : Number(setting(panel, [], "lastScreen", -1));
}
// KDE reads a list as one text, but wants a list back. A comma or backslash inside an entry has a backslash before it.
var lists = ["launchers", "groupingAppIdBlacklist", "groupingLauncherUrlBlacklist", "selectedTimeZones", "enabledCalendarPlugins"];
function listOf(text) {
    return (String(text).match(/(\\.|[^\\,])+/g) || []).map(function (x) { return x.replace(/\\(.)/g, "$1"); });
}
function copySettings(from, to) {
    from.currentConfigGroup = [];
    from.configGroups.forEach(function (group) {
        if (group === "Shortcuts") return;                  // a key belongs to one button
        from.currentConfigGroup = to.currentConfigGroup = [group];
        from.configKeys.forEach(function (key) {
            var value = from.readConfig(key, "");
            to.writeConfig(key, lists.indexOf(key) >= 0 ? listOf(value) : value);
        });
    });
    from.currentConfigGroup = to.currentConfigGroup = [];
}
function copy(main, screen) {
    var panel = new Panel;
    panel.location = main.location;
    panel.height = main.height;
    panel.floating = main.floating;
    panel.hiding = main.hiding;
    panel.opacity = main.opacity;
    panel.alignment = main.alignment;
    panel.lengthMode = main.lengthMode;
    if (main.lengthMode !== "fill") {
        panel.minimumLength = main.minimumLength;
        panel.maximumLength = main.maximumLength;
    }
    panel.currentConfigGroup = ["Vatayana"];
    panel.writeConfig("EveryScreen", true);
    panel.currentConfigGroup = [];
    var order = String(setting(main, ["General"], "AppletOrder", "")).split(";").map(Number);
    var widgets = main.widgets().slice().sort(function (a, b) { return order.indexOf(a.id) - order.indexOf(b.id); });
    widgets.forEach(function (w) {
        if (w.type === "org.kde.plasma.systemtray") return;
        var twin = panel.addWidget(w.type);
        if (!twin) return;
        copySettings(w, twin);
        if (w.type === "org.vatayana.start") {              // the same pinned apps, also when they change
            twin.currentConfigGroup = ["General"];
            twin.writeConfig("pinnedWith", w.id);
        }
    });
    panel.screen = screen;          // last: this makes it appear, and then KDE forgets its height
}

var all = panels(), ours = [], others = [];
for (var i = 0; i < all.length; i++) {
    (String(setting(all[i], ["Vatayana"], "EveryScreen", false)) === "true" ? ours : others).push(all[i]);
}
if (String(ConfigFile("vatayanarc", "Look").readEntry("EveryScreen")) !== "true") {
    ours.forEach(function (panel) { panel.remove(); });
} else {
    var mains = others.filter(function (panel) { return screenOf(panel) === 0 && isTaskbar(panel); });
    for (var screen = 1; screen < screenCount && ours.length < 12; screen++) {     // so that a mistake can't go on for ever
        var here = function (panel) { return screenOf(panel) === screen; };
        if (ours.some(here) || others.filter(here).some(isTaskbar)) continue;       // someone's own taskbar stays the only one
        var taken = others.filter(here).map(function (panel) { return panel.location; });
        mains.forEach(function (main) { if (taken.indexOf(main.location) < 0) copy(main, screen); });
    }
}
