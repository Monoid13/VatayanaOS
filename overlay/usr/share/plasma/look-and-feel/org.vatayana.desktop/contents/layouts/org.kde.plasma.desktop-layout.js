// Vatayana Modern: taskbar along the bottom, start button and apps in the middle.

var pinnedToBar = [
    "applications:org.kde.dolphin.desktop", "applications:firefox_firefox.desktop",
    "applications:vatayana-word.desktop", "applications:org.kde.discover.desktop", "applications:systemsettings.desktop"
];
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
    clock.writeConfig("autoFontAndSize", false);           // small and quiet, time above date
    clock.writeConfig("fontSize", 9);
    clock.writeConfig("fontWeight", 400);
}

// [          ][Start][all windows][apps][          ][tray][clock][show desktop]
var panel = new Panel;
panel.location = "bottom";
panel.height = 48;
panel.floating = false;                                // right to the edges
panel.addWidget("org.kde.plasma.panelspacer");
addStart(panel);
panel.addWidget("org.vatayana.taskview");
var apps = panel.addWidget("org.kde.plasma.icontasks");
apps.currentConfigGroup = ["General"];
apps.writeConfig("fill", false);
apps.writeConfig("launchers", pinnedToBar);
apps.writeConfig("groupedTaskVisualization", 1);       // an app with several windows shows them all, to choose one
panel.addWidget("org.kde.plasma.panelspacer");
panel.addWidget("org.kde.plasma.systemtray");
addClock(panel, true);
panel.addWidget("org.vatayana.peek");

// The desktop: the golden sea, and icons you can double-click.
var desktops = desktopsForActivity(currentActivity());
for (var i = 0; i < desktops.length; i++) {
    desktops[i].wallpaperPlugin = "org.kde.image";
    desktops[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktops[i].writeConfig("Image", "file:///usr/share/wallpapers/Vatayana/");
    // Icons run down the left side, as in Windows
    desktops[i].currentConfigGroup = ["General"];
    desktops[i].writeConfig("arrangement", 1);
}
