// Vatayana Dock: a slim bar along the top and a dock of apps at the bottom.

var pinnedToBar = [
    "applications:org.kde.dolphin.desktop", "applications:firefox_firefox.desktop",
    "applications:vatayana-word.desktop", "applications:org.kde.discover.desktop", "applications:systemsettings.desktop"
].filter(app => app !== "applications:vatayana-word.desktop" || applicationExists("vatayana-word.desktop"));      // see office-apps
function addStart(panel) {
    var start = panel.addWidget("org.vatayana.start");
    start.currentConfigGroup = ["Shortcuts"];
    start.writeConfig("global", "Alt+F1");                 // KDE turns the Windows-logo key into this
}
function addClock(panel, date) {
    var clock = panel.addWidget("org.kde.plasma.digitalclock");
    clock.currentConfigGroup = ["Appearance"];
    clock.writeConfig("showDate", date);
    clock.writeConfig("dateFormat", "shortDate");
    clock.writeConfig("autoFontAndSize", false);           // clear from afar, time above date
    clock.writeConfig("fontSize", 11);
    clock.writeConfig("fontWeight", 700);
}

// Top: [Start][all windows][menus of the open app        ][tray][clock]     Bottom: a dock
var bar = new Panel;
bar.location = "top";
bar.height = 2 * Math.floor(gridUnit * 1.6 / 2);
bar.floating = false;
addStart(bar);
bar.addWidget("org.vatayana.taskview");
bar.addWidget("org.kde.plasma.appmenu");
bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.kde.plasma.systemtray");
addClock(bar, false);
var dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.floor(gridUnit * 3.2 / 2);
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.minimumLength = gridUnit * 8;
dock.maximumLength = gridUnit * 50;
var apps = dock.addWidget("org.kde.plasma.icontasks");
apps.currentConfigGroup = ["General"];
apps.writeConfig("launchers", pinnedToBar);
apps.writeConfig("groupedTaskVisualization", 1);       // an app with several windows shows them all, to choose one
dock.addWidget("org.vatayana.onename");                 // previews with only the window's own title

// The desktop: the sea under a golden sky, and icons you can double-click.
var desktops = desktopsForActivity(currentActivity());
for (var i = 0; i < desktops.length; i++) {
    desktops[i].wallpaperPlugin = "org.vatayana.sea";       // moves, and keeps still on battery
    // Icons run down the left side, as in Windows
    desktops[i].currentConfigGroup = ["General"];
    desktops[i].writeConfig("arrangement", 1);
}
