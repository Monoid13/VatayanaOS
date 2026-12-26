.pragma library
.import "rank.js" as Rank
/* What people type in Windows' Start menu, and what does it here. KDE's own search only knows its own names: "power options"
   found nothing at all. Each line: an app or a page of Settings, then English, Chinese, Spanish, French and German.
   check-system.sh looks whether each of them is there. */
const table = `
systemsettings|control panel|控制面板|panel de control|panneau de configuration|systemsteuerung
org.kde.plasma-systemmonitor|task manager|任务管理器|administrador de tareas|gestionnaire des tâches|task-manager
org.kde.plasma-systemmonitor|taskmgr|taskmgr|taskmgr|taskmgr|taskmgr
org.kubuntu.driver-manager|device manager|设备管理器|administrador de dispositivos|gestionnaire de périphériques|geräte-manager
org.kde.partitionmanager|disk management|磁盘管理|administración de discos|gestion des disques|datenträgerverwaltung
org.kde.filelight|disk cleanup|磁盘清理|liberador de espacio en disco|nettoyage de disque|datenträgerbereinigung
org.kde.filelight|storage|存储|almacenamiento|stockage|speicher
org.kde.konsole|command prompt|命令提示符|símbolo del sistema|invite de commandes|eingabeaufforderung
org.kde.konsole|cmd|cmd|cmd|cmd|cmd
org.kde.konsole|powershell|powershell|powershell|powershell|powershell
org.kde.kwrite|notepad|记事本|bloc de notas|bloc-notes|editor
vatayana-calculator|calculator|计算器|calculadora|calculatrice|rechner
org.kde.kolourpaint|paint|画图|paint|paint|paint
org.kde.spectacle|snipping tool|截图工具|recortes|outil capture|snipping tool
org.kde.dolphin|file explorer|文件资源管理器|explorador de archivos|explorateur de fichiers|datei-explorer
org.kde.dolphin|this pc|此电脑|este equipo|ce pc|dieser pc
vatayana-updates|windows update|windows 更新|windows update|windows update|windows update
vatayana-updates|check for updates|检查更新|buscar actualizaciones|rechercher des mises à jour|nach updates suchen
vatayana-welcome|windows security|windows 安全中心|seguridad de windows|sécurité windows|windows-sicherheit
vatayana-network|windows firewall|防火墙|firewall de windows|pare-feu|windows-firewall
org.kde.discover|add or remove programs|添加或删除程序|agregar o quitar programas|ajouter ou supprimer des programmes|programme hinzufügen oder entfernen
org.kde.discover|programs and features|程序和功能|programas y características|programmes et fonctionnalités|programme und features
org.kde.discover|uninstall|卸载|desinstalar|désinstaller|deinstallieren
org.kde.discover|microsoft store|微软商店|microsoft store|microsoft store|microsoft store
timeshift-gtk|system restore|系统还原|restaurar sistema|restauration du système|systemwiederherstellung
vatayana-backup|file history|文件历史记录|historial de archivos|historique des fichiers|dateiversionsverlauf
vatayana-encryption|bitlocker|bitlocker|bitlocker|bitlocker|bitlocker
vatayana-encryption|device encryption|设备加密|cifrado de dispositivo|chiffrement de l'appareil|geräteverschlüsselung
kcm_powerdevilprofilesconfig|power options|电源选项|opciones de energía|options d'alimentation|energieoptionen
kcm_powerdevilprofilesconfig|power plan|电源计划|plan de energía|mode de gestion de l'alimentation|energiesparplan
kcm_pulseaudio|volume mixer|音量合成器|mezclador de volumen|mélangeur de volume|lautstärkemixer
kcm_pulseaudio|sound settings|声音设置|configuración de sonido|paramètres de son|soundeinstellungen
kcm_kscreen|brightness|亮度|brillo|luminosité|helligkeit
kcm_kscreen|display settings|显示设置|configuración de pantalla|paramètres d'affichage|anzeigeeinstellungen
kcm_kscreen|screen resolution|屏幕分辨率|resolución de pantalla|résolution d'écran|bildschirmauflösung
kcm_nightlight|night light|夜间模式|luz nocturna|éclairage nocturne|nachtmodus
kcm_bluetooth|bluetooth|蓝牙|bluetooth|bluetooth|bluetooth
vatayana-network|wifi|wifi|wifi|wifi|wlan
vatayana-network|network status|网络状态|estado de red|état du réseau|netzwerkstatus
vatayana-network|ipconfig|ipconfig|ipconfig|ipconfig|ipconfig
vatayana-network|vpn|vpn|vpn|vpn|vpn
kcm_printer_manager|printers|打印机|impresoras|imprimantes|drucker
kcm_mouse|mouse settings|鼠标设置|configuración del mouse|paramètres de la souris|mauseinstellungen
kcm_touchpad|touchpad|触摸板|panel táctil|pavé tactile|touchpad
kcm_cursortheme|mouse pointer|鼠标指针|puntero del mouse|pointeur de souris|mauszeiger
kcm_keyboard|keyboard settings|键盘设置|configuración del teclado|paramètres du clavier|tastatureinstellungen
vatayana-languages|language settings|语言设置|configuración de idioma|paramètres de langue|spracheinstellungen
kcm_clock|date and time|日期和时间|fecha y hora|date et heure|datum und uhrzeit
kcm_regionandlang|region|区域|región|région|region
kcm_users|user accounts|用户帐户|cuentas de usuario|comptes d'utilisateurs|benutzerkonten
vatayana-sign-in|change password|更改密码|cambiar contraseña|modifier le mot de passe|kennwort ändern
vatayana-sign-in|pin|pin|pin|pin|pin
vatayana-sign-in|fingerprint|指纹|huella digital|empreinte digitale|fingerabdruck
kcm_screenlocker|lock screen|锁屏|pantalla de bloqueo|écran de verrouillage|sperrbildschirm
kcm_wallpaper|wallpaper|壁纸|fondo de pantalla|fond d'écran|hintergrundbild
kcm_wallpaper|desktop background|桌面背景|fondo de escritorio|arrière-plan du bureau|desktophintergrund
vatayana-welcome|dark mode|深色模式|modo oscuro|mode sombre|dunkler modus
vatayana-welcome|taskbar settings|任务栏设置|configuración de la barra de tareas|paramètres de la barre des tâches|taskleisteneinstellungen
kcm_lookandfeel|themes|主题|temas|thèmes|designs
kcm_fontinst|fonts|字体|fuentes|polices|schriftarten
kcm_autostart|startup apps|启动应用|aplicaciones de inicio|applications de démarrage|autostart-apps
kcm_autostart|msconfig|msconfig|msconfig|msconfig|msconfig
kcm_componentchooser|default apps|默认应用|aplicaciones predeterminadas|applications par défaut|standard-apps
kcm_notifications|notifications|通知|notificaciones|notifications|benachrichtigungen
kcm_notifications|focus assist|专注助手|asistente de concentración|assistant de concentration|benachrichtigungsassistent
kcm_access|ease of access|轻松使用|accesibilidad|options d'ergonomie|erleichterte bedienung
kcm_access|magnifier|放大镜|lupa|loupe|bildschirmlupe
kcm_access|narrator|讲述人|narrador|narrateur|sprachausgabe
vatayana-keyboard|on-screen keyboard|屏幕键盘|teclado en pantalla|clavier visuel|bildschirmtastatur
org.kde.kcharselect|character map|字符映射表|mapa de caracteres|table des caractères|zeichentabelle
org.remmina.Remmina|remote desktop connection|远程桌面连接|conexión a escritorio remoto|connexion bureau à distance|remotedesktopverbindung
org.remmina.Remmina|mstsc|mstsc|mstsc|mstsc|mstsc
org.kde.kinfocenter|system information|系统信息|información del sistema|informations système|systeminformationen
org.kde.kinfocenter|about your pc|关于|acerca de|à propos|info zu
org.kde.kinfocenter|dxdiag|dxdiag|dxdiag|dxdiag|dxdiag
org.kde.kwalletmanager|credential manager|凭据管理器|administrador de credenciales|gestionnaire d'identification|anmeldeinformationsverwaltung
org.kde.kamoso|camera|相机|cámara|caméra|kamera
org.kde.kdeconnect.app|phone link|手机连接|enlace móvil|mobile connecté|smartphone-link
org.kde.skanpage|scan|扫描|escanear|numériser|scannen
org.kde.elisa|windows media player|windows media player|reproductor de windows media|lecteur windows media|windows media player
org.kde.ark|unzip|解压|descomprimir|décompresser|entpacken
kcm_proxy|proxy settings|代理设置|configuración de proxy|paramètres de proxy|proxyeinstellungen
kcm_baloofile|indexing options|索引选项|opciones de indización|options d'indexation|indizierungsoptionen
`.trim().split("\n").map(line => line.split("|")).map(([app, ...names]) => ({ app: app + ".desktop", names: names.map(Rank.plain) }));

const languages = ["en", "zh", "es", "fr", "de"];

/* The apps and pages meant by what was typed, the surest first: [{ app, sure: was it the whole name? }].
   A whole name counts in every language, its beginning only in English and the person's own. */
function called(typed, language) {
    const wanted = Rank.plain(typed).trim(), own = languages.indexOf(String(language).slice(0, 2));
    const enough = wanted.length > 2 || /[\u3400-\u9fff]{2}/.test(wanted);
    const sure = table.filter(x => x.names.includes(wanted));
    const maybe = enough ? table.filter(x => !sure.includes(x) && (x.names[0].startsWith(wanted) || own > 0 && x.names[own].startsWith(wanted))) : [];
    const apps = new Set();
    return [...sure.map(x => ({ app: x.app, sure: true })), ...maybe.map(x => ({ app: x.app, sure: false }))]
        .filter(x => !apps.has(x.app) && apps.add(x.app)).slice(0, 3);
}
