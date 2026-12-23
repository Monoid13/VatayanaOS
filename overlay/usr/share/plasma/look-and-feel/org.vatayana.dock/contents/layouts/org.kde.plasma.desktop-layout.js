// Vatayana Dock: a slim bar along the top and a dock of apps at the bottom.

var pinnedToStart = [
    "preferred://browser", "org.kde.dolphin.desktop", "org.kde.discover.desktop", "systemsettings.desktop",
    "vatayana-word.desktop", "vatayana-excel.desktop", "vatayana-powerpoint.desktop", "vatayana-outlook.desktop",
    "libreoffice-writer.desktop", "libreoffice-calc.desktop", "org.kde.kcalc.desktop", "vatayana-welcome.desktop"
];
var pinnedToBar = [
    "applications:org.kde.dolphin.desktop", "applications:firefox_firefox.desktop",
    "applications:vatayana-word.desktop", "applications:org.kde.discover.desktop", "applications:systemsettings.desktop"
];
function addStart(panel, widget) {
    var start = panel.addWidget(widget);
    start.currentConfigGroup = ["General"];
    start.writeConfig("icon", "vatayana-start");
    start.writeConfig("favorites", pinnedToStart);
    start.writeConfig("favoritesPortedToKAstats", false);
    start.writeConfig("favoritesDisplay", 0);              // pinned apps as tiles
    start.writeConfig("applicationsDisplay", 1);           // all apps as a list
    start.writeConfig("showActionButtonCaptions", true);
    start.currentConfigGroup = ["Shortcuts"];
    start.writeConfig("global", "Alt+F1");                 // KDE turns the Windows-logo key into this
}
function addClock(panel, date) {
    var clock = panel.addWidget("org.kde.plasma.digitalclock");
    clock.currentConfigGroup = ["Appearance"];
    clock.writeConfig("showDate", date);
    clock.writeConfig("dateFormat", "shortDate");
}

// Top: [Start][menus of the open app        ][tray][clock]     Bottom: a dock
var bar = new Panel;
bar.location = "top";
bar.height = 2 * Math.floor(gridUnit * 1.6 / 2);
addStart(bar, "org.kde.plasma.kickoff");
bar.addWidget("org.kde.plasma.appmenu");
bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.kde.plasma.systemtray");
addClock(bar, false);
var dock = new Panel;
dock.location = "bottom";
dock.height = 2 * Math.floor(gridUnit * 3.2 / 2);
dock.alignment = "center";
dock.lengthMode = "fit";                                   // newer Plasma
dock.minimumLength = gridUnit * 8;
dock.maximumLength = gridUnit * 50;
var apps = dock.addWidget("org.kde.plasma.icontasks");
apps.currentConfigGroup = ["General"];
apps.writeConfig("launchers", pinnedToBar);

// The desktop: the golden sea, and icons you can double-click.
var desktops = desktopsForActivity(currentActivity());
for (var i = 0; i < desktops.length; i++) {
    desktops[i].wallpaperPlugin = "org.kde.image";
    desktops[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktops[i].writeConfig("Image", "file:///usr/share/wallpapers/Vatayana/");
}
