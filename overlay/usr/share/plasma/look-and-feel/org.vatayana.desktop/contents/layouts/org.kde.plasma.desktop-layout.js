// The Vatayana desktop: one taskbar along the bottom of the screen.
//   [            ][Start][pinned and open apps][            ][tray][clock][show desktop]
// The two stretchy spacers keep the Start button and apps in the middle.

var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.floor(gridUnit * 2.6 / 2);
panel.alignment = "center";

panel.addWidget("org.kde.plasma.panelspacer");

var start = panel.addWidget("org.kde.plasma.kickoff");
start.currentConfigGroup = ["General"];
start.writeConfig("icon", "vatayana-start");
start.writeConfig("favorites", [               // pinned apps
    "preferred://browser", "org.kde.dolphin.desktop", "org.kde.discover.desktop", "systemsettings.desktop",
    "vatayana-word.desktop", "vatayana-excel.desktop", "vatayana-powerpoint.desktop", "vatayana-outlook.desktop",
    "libreoffice-writer.desktop", "libreoffice-calc.desktop", "org.kde.plasma-systemmonitor.desktop", "org.kde.kcalc.desktop"
]);
start.writeConfig("favoritesDisplay", 0);      // pinned apps as a grid of tiles
start.writeConfig("applicationsDisplay", 1);   // "All apps" as a list
start.writeConfig("showActionButtonCaptions", true);

var apps = panel.addWidget("org.kde.plasma.icontasks");
apps.currentConfigGroup = ["General"];
apps.writeConfig("fill", false);               // just as wide as its icons, so it can sit in the middle
apps.writeConfig("launchers", [               // pinned to the taskbar
    "applications:org.kde.dolphin.desktop",
    "applications:firefox_firefox.desktop",
    "applications:org.kde.kate.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
]);

panel.addWidget("org.kde.plasma.panelspacer");

panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "shortDate");
clock.writeConfig("use24hFormat", 0);          // follow the language's usual clock

panel.addWidget("org.kde.plasma.showdesktop");

// The desktop: the Vatayana wallpaper, and icons you can double-click.
var desktops = desktopsForActivity(currentActivity());
for (var i = 0; i < desktops.length; i++) {
    var d = desktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/Vatayana/");
}
