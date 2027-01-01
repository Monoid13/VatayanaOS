# Vatayana-Handbuch

Wie Sie Vatayana installieren, jeden Tag benutzen und die häufigsten Probleme lösen. In Vatayana steht es auch im Startmenü: Suchen Sie nach **Handbuch**.

## Installieren

Sie brauchen die Vatayana-Datei (.iso) und einen USB-Stick mit 8 GB.

**Windows behalten?** Gehen Sie zuerst zu **Windows und Vatayana zusammen**.

### 1. Den USB-Stick machen

**Das löscht den Stick.** Merken Sie sich auch Ihr Windows-Passwort, nicht nur die PIN.

1. Stecken Sie ihn in einen beliebigen Computer.
2. Öffnen Sie [balenaEtcher](https://etcher.balena.io/).
3. Wählen Sie die Vatayana-Datei, dann den Stick. Starten Sie.

### 2. Vom Stick starten

1. Stecken Sie ihn in den gewünschten Computer. Starten Sie neu.
2. Tippen Sie auf die Taste fürs Boot-Menü: F12, F9, F8 oder Esc.
3. Wählen Sie den USB-Stick.
4. Wählen Sie **Try or Install Vatayana**.
5. Testen Sie WLAN und Ton. Noch ist nichts geändert.

### 3. Installieren

**„Festplatte löschen“ löscht alles, auch Windows. Kopieren Sie zuerst Ihre Dateien auf eine andere Festplatte.**

1. Drücken Sie in **Willkommen** auf **Installieren**.
2. Beantworten Sie die Fragen.
3. Wählen Sie auf der Seite **Partitionen** **Festplatte löschen**.
4. Auf einem Laptop: Haken bei **Diesen Computer verschlüsseln**.
5. Starten Sie am Ende neu und ziehen Sie den Stick ab.

Verschlüsselt? Machen Sie jetzt einen **Wiederherstellungsschlüssel**: siehe **Verschlüsselung** unten.

### Wenn der Stick nicht geht

| Problem | Das hilft |
|---|---|
| Das alte System startet | Starten Sie neu und tippen Sie früher auf die Taste. Oft zeigt der Bildschirm, welche es ist. |
| Der Bildschirm ist schwarz oder verzerrt | Starten Sie noch einmal und wählen Sie **Vatayana (safe graphics)**. |

### Auf einem externen Laufwerk installieren

Nehmen Sie eine SSD ab 32 GB, keinen USB-Stick.

**Stecken Sie zuerst die eigene Festplatte des Computers ab, wenn das geht. Wenn nicht, wählen Sie mit Vorsicht.**

1. Wählen Sie oben auf der Seite **Partitionen** das externe Laufwerk.
2. Wählen Sie **Festplatte löschen**. Das löscht das ganze Laufwerk.
3. Sehen Sie **Speicherort des Bootloaders**? Wählen Sie auch dort das externe Laufwerk.
4. Zum Benutzen: einstecken und im Boot-Menü wählen.

## Windows und Vatayana zusammen

Sie können beide behalten. Machen Sie diese vier Teile der Reihe nach.

### 1. In Windows: Verschlüsselung prüfen

**Kopieren Sie zuerst Ihre wichtigen Dateien auf eine andere Festplatte.**

1. Suchen Sie in den Windows-Einstellungen nach **Geräteverschlüsselung** oder **BitLocker**.
2. Aus? Weiter mit Teil 2.
3. An? Suchen Sie Ihren Wiederherstellungsschlüssel: account.microsoft.com/devices/recoverykey.
4. Speichern Sie ihn außerhalb dieses Computers.
5. Schalten Sie die Verschlüsselung aus. Warten Sie, bis das fertig ist.

Meist können Sie sie später wieder einschalten. Soll sie an bleiben, siehe **Wenn Windows verschlüsselt bleibt**.

### 2. In Windows: Schnellstart ausschalten

1. Öffnen Sie **Systemsteuerung → Energieoptionen**.
2. Klicken Sie auf **Auswählen, was beim Drücken des Netzschalters geschehen soll**.
3. Klicken Sie auf **Einige Einstellungen sind momentan nicht verfügbar**.
4. Haken weg bei **Schnellstart aktivieren**, dann speichern.

### 3. In Windows: Platz machen

1. Rechtsklick auf Start, dann **Datenträgerverwaltung** öffnen.
2. Rechtsklick auf **C:**, dann **Volume verkleinern** wählen.
3. Tippen Sie 100000 ein, für 100 GB. Das Mindeste ist 40000.
4. Verkleinern Sie. Lassen Sie den neuen Platz leer.
5. Wählen Sie **Herunterfahren**, nicht Energie sparen oder Ruhezustand.

### 4. Vatayana installieren

**Wählen Sie hier nie „Festplatte löschen“: Das löscht Windows.**

1. Starten Sie vom USB-Stick, wie oben.
2. Drücken Sie in **Willkommen** auf **Installieren**. Kommt eine Warnung, lesen Sie sie zuerst.
3. Wählen Sie auf der Seite **Partitionen** **Ersetze eine Partition**.
4. Klicken Sie im Balken **Aktuell** auf den leeren Platz.
5. Lesen Sie die **Zusammenfassung**. Keine Partition darf gelöscht werden.
6. Starten Sie am Ende neu und ziehen Sie den Stick ab.

### Beide benutzen

- **Bei jedem Start** wählen Sie im Menü. Nach 10 Sekunden startet Vatayana.
- **Zu Windows:** Suchen Sie im Startmenü nach **Neu starten mit Windows**.
- **Zu Vatayana:** Starten Sie Windows einfach neu.
- **Ihre Windows-Dateien** sind in **Dateien** unter **Geräte**. Windows kann die von Vatayana nicht öffnen.

### Wenn Windows verschlüsselt bleibt

**Wählen Sie im Installationsprogramm nie den Teil namens „BitLocker“: Das löscht Windows.**

- Speichern Sie zuerst den Wiederherstellungsschlüssel außerhalb dieses Computers.
- Machen Sie in Windows Platz, wie oben.
- Starten Sie Windows aus dem Menü von Vatayana, mit **Neu starten mit Windows** oder über das Boot-Menü des Computers.
- Fragt es aus dem Menü von Vatayana jedes Mal nach dem Wiederherstellungsschlüssel? Nehmen Sie einen der anderen Wege.

### Wenn Windows startet, ohne zu fragen

Das kann nach einem großen Windows-Update passieren.

1. Öffnen Sie das Boot-Menü: F12, F9, F8 oder Esc.
2. Wählen Sie **ubuntu**: Das ist Vatayana. Fehlt es? Wählen Sie den Namen der Festplatte.
3. Öffnen Sie in Vatayana **Willkommen** und wählen Sie **Apps**.
4. Drücken Sie **Zurückholen**.

### Wenn etwas nicht klappt

| Problem | Das hilft |
|---|---|
| Windows-Dateien gehen auf, lassen sich aber nicht ändern | Schalten Sie den Schnellstart aus, wie oben. |
| Windows fragt nach einem BitLocker-Wiederherstellungsschlüssel | Geben Sie den gespeicherten ein. |
| Windows sagt, dass Ihre PIN nicht verfügbar ist | Melden Sie sich mit dem Passwort an. Richten Sie die PIN dann neu ein: **Einstellungen → Konten → Anmeldeoptionen**. Löschen Sie dafür nie das TPM: Damit gehen auch andere Schlüssel verloren. |
| Die Uhr geht im Frühjahr oder Herbst falsch | Gehen Sie eine Minute online. |
| Die Uhr geht falsch, und Windows steht auf Weltzeit (UTC) | Öffnen Sie in Vatayana **Terminal** und führen Sie `sudo timedatectl set-local-rtc 0` aus. |
| **Neu starten mit Windows** gibt es nicht | Starten Sie neu und wählen Sie Windows im Menü. |
| **Zurückholen** hilft nicht | Setzen Sie **ubuntu** in den Firmware-Einstellungen des Computers an die erste Stelle. |
| Ein Acer hat kein Boot-Menü | Drücken Sie beim Start F2. Schalten Sie unter **Main** das **F12 Boot Menu** ein. |
| Ein Acer vergisst **ubuntu** | Drücken Sie F2 und setzen Sie ein Supervisor-Passwort. Wählen Sie dann `EFI/ubuntu/shimx64.efi` unter **Security → Select an UEFI file as trusted**. |
| Das Installationsprogramm zeigt die Festplatte nicht | Vielleicht versteckt Intel RST sie (RAID, Optane). Stellen Sie nicht einfach auf AHCI um: Windows startet dann vielleicht nicht mehr. Speichern Sie den Wiederherstellungsschlüssel und lesen Sie, [was Ubuntu über RST schreibt](https://documentation.ubuntu.com/desktop/en/latest/reference/intel-rst-during-ubuntu-installation/) (auf Englisch). |
| In den Firmware-Einstellungen steht **VMD** | Lassen Sie es an. Vatayana kann diese Festplatten benutzen. |

## Wo finde ich was?

Was Sie von Windows kennen, und wo Sie es hier finden. **Willkommen → Wo finde ich was?** hat eine längere Liste mit Knöpfen und einer Suche.

| In Windows | Hier |
|---|---|
| Systemsteuerung | **Einstellungen** (Windows+I) |
| Task-Manager | **Task-Manager** (Strg+Umschalt+Esc, oder Rechtsklick auf Start) |
| Explorer, Dieser PC | **Dateien** (Windows+E) |
| C: und D: | Es gibt keine Laufwerksbuchstaben. Andere Festplatten und USB-Sticks stehen links in **Dateien** |
| Papierkorb | Auf dem Desktop, und links in **Dateien** |
| Programme hinzufügen oder entfernen | **App Store**, unter **Installierte Apps** |
| Windows Update | **Updates** |
| Windows-Sicherheit | **Willkommen → Sicherheit** |
| Geräte-Manager | **Treiber**. Was im Computer steckt, steht in **Systeminformationen** |
| Datenträgerverwaltung | **Datenträger** |
| Datenträgerbereinigung | **Speicherplatz** |
| Systemwiederherstellung | **Wiederherstellungspunkte** |
| Editor (Notepad) | **Texteditor** |
| Paint | **Paint** |
| Druck-Taste | Dieselbe Taste |
| Strg+Alt+Entf | Dieselben Tasten: Dort können Sie neu starten, herunterfahren oder sich abmelden |
| Eingabeaufforderung, PowerShell | **Terminal**, mit anderen Befehlen als in Windows |

## Wie geht das?

| Um das zu tun | So geht's |
|---|---|
| Ein PDF unterschreiben | Doppelklicken Sie darauf, dann öffnet es sich in Firefox. Drücken Sie oben auf **Unterschrift hinzufügen**, zeichnen oder tippen Sie Ihren Namen, schieben Sie ihn an seinen Platz, und speichern Sie die Datei |
| Eine Seite scannen | Schalten Sie den Scanner ein, öffnen Sie **Scanner**, drücken Sie auf **Scannen**, und speichern Sie die Seite als PDF oder Bild |
| Einen Beamer oder zweiten Bildschirm nutzen | Schließen Sie ihn an, drücken Sie Windows+P, und wählen Sie |
| Bluetooth-Kopfhörer verbinden | Halten Sie die Taste der Kopfhörer gedrückt, bis ihr Licht blinkt. Klicken Sie dann auf das Bluetooth-Zeichen in der Taskleiste, und fügen Sie sie als neues Gerät hinzu |
| Die Zeitzone ändern | Klicken Sie mit der rechten Maustaste auf die Uhr in der Taskleiste, öffnen Sie die Einstellungen für Datum und Zeit, und wählen Sie die Zeitzone |
| Den Laptop verleihen | Öffnen Sie **Einstellungen → Benutzer**, und fügen Sie einen Benutzer vom Typ **Standard** hinzu. Melden Sie sich dann ab. Er bekommt einen eigenen Desktop und kann weder Ihre Dateien öffnen noch das System ändern |
| Einen neuen Desktop anlegen | Drücken Sie Windows+Tab, und klicken Sie oben auf das Pluszeichen. Mit Windows+Strg+Links und Rechts wechseln Sie zwischen ihnen |

## Der Desktop

- **Startmenü:** Drücken Sie die Windows-Taste. Es zeigt Ihre angehefteten Apps und gleich darunter alle anderen von A bis Z. **Alle Apps** zeigt nur die ganze Liste. Tippen Sie, um Apps, Einstellungen und Dateien zu suchen. Die zuletzt geöffneten Dateien sind hinter **Letzte Dateien**.
- **Eine App anheften:** Klicken Sie sie im Startmenü mit der rechten Maustaste an.
- **Rechtsklick auf Start** zeigt Task-Manager, Einstellungen, Dateien und ein paar weitere.
- **Fenster nebeneinander andocken:** Ziehen Sie eines an den Bildschirmrand, oder drücken Sie Windows+Links oder Windows+Rechts. Auf der freien Seite erscheinen dann Ihre anderen Fenster: Klicken Sie eines an, um es dort zu platzieren.
- **Drei Finger auf dem Touchpad:** Streichen Sie nach oben, um alle Fenster zu sehen, und nach unten, um zurückzugehen oder den Desktop anzuzeigen.
- **Mehrere Desktops:** Drücken Sie den Knopf neben Start, oder Windows+Tab, und dann oben auf **+**. Mit drei Fingern nach links oder rechts wechseln Sie den Desktop. Nach einem Neustart sind sie noch da.
- **Den Bildschirm fotografieren:** Drücken Sie Druck und ziehen Sie einen Rahmen. Das Bild kann gleich eingefügt werden und wird auch unter **Bilder → Bildschirmfotos** gespeichert. Dieselbe App, **Snipping Tool**, nimmt den Bildschirm als Video auf. Aufnahmen liegen als WebM unter **Videos → Bildschirmaufnahmen**. Braucht ein Programm wie PowerPoint MP4, wählen Sie es in den Einstellungen des Snipping Tools unter **Videos speichern**.
- **Eine kurze Notiz schreiben:** Öffnen Sie **Texteditor**.
- **Notizen mit Mathematik:** Öffnen Sie **Notizen**. Jede Notiz ist ein Tabellenblatt, und die Leiste darüber hat alle Zeichen und alle Teile von Formeln: Ein Klick setzt sie dorthin, wo der Cursor ist. Mit Strg+F finden Sie eines nach seinem Namen. **Tab** geht zur nächsten Stelle einer Formel, **Enter** schließt die Zelle ab, und **Umschalt+Enter** beginnt eine neue Zeile, auch in einer Matrix. In einer gemischten Ableitung oder in geschachtelten Integralen kommt damit eine Variable dazu. Eine Zelle mit `=A1+B1` rechnet das aus; mit einem Leerzeichen, wie bei `= 5`, bleibt sie, wie sie ist. **Strg+D** kopiert die erste gewählte Zelle in die darunter, **Strg+R** in die daneben, und was gewählte Zahlen zusammen ergeben, steht unter der Tabelle. Ziehen Sie am Rand einer Spalte, einer Zeile oder eines ausgewählten Bildes, um die Größe zu ändern. Notizen werden von selbst unter **Dokumente → Notes** gespeichert, und **Exportieren** macht daraus eine Excel-Datei oder ein Bild. In der Excel-Datei sind Formeln Bilder.
- **Rechnen:** Öffnen Sie **Rechner**, oder drücken Sie die Rechner-Taste der Tastatur. Der Knopf oben links führt zu wissenschaftlichem Rechnen, Kurven, Programmierer-Zahlen, Datum, Einheiten und Währungen. In **Standard** wird jeder Schritt sofort ausgerechnet, wie in Windows: 2 + 3 × 4 ergibt 20. In **Wissenschaftlich** gilt Punkt vor Strich, und es ergibt 14. **Grafik** zeichnet Kurven, Gleichungen, Flächen und Punkte, mit Schiebereglern für Buchstaben wie a und Tabellen mit einer Kurve durch ihre Punkte. **3D-Grafik** zeichnet Kurven im Raum und Flächen: Ziehen Sie, um sie zu drehen, und wählen Sie **Einzelheiten**, um mehr über die gewählte Zeile zu sehen. **Algebra** löst Gleichungen und rechnet mit Ableitungen, Integralen, Matrizen, Statistik, Mengen und mehr, ganz ohne Internet: Zeigen Sie auf ein Zeichen, um ein Beispiel zu sehen, und wählen Sie **Rechenweg zeigen**, um zu sehen, wie eine Antwort zustande kommt. Mit `a := 5` oder `f(x) := x² + 1` merkt sie sich einen Wert oder eine Funktion, und die Pfeiltaste nach oben holt frühere Fragen zurück. Sie können auch in Worten fragen, zum Beispiel „Fläche zwischen x² und x + 2“, oder LaTeX einfügen. **Algebra** kennt auch Einheiten und Konstanten, zum Beispiel `60 mph in km/h`, Folgen, statistische Tests, Dreiecke und andere Formen, Reaktionsgleichungen, Kredite und Daten: Die Tasten unter **Mehr** zeigen, wie es geht. Die Wechselkurse kommen von der Europäischen Zentralbank, und nur, wenn Sie **Währung** öffnen.
- **Ohne Tastatur schreiben:** Öffnen Sie **Bildschirmtastatur**. Sie funktioniert mit Maus oder Touchscreen. Auch auf dem Anmelde- und dem Sperrbildschirm gibt es einen Knopf dafür.
- **Chinesisch, Japanisch oder eine andere Sprache schreiben:** siehe **Sprachen** weiter unten.
- **Das Aussehen ändern:** Öffnen Sie **Willkommen** und wählen Sie **Aussehen**. Es gibt drei Anordnungen, Hell und Dunkel und acht Farben. Bei zwei oder mehr Bildschirmen hilft dort auch **Taskleiste auf jedem Bildschirm**.
- **Bewegtes Wasser, Animationen und durchscheinende Menüs aus- oder einschalten:** Öffnen Sie **Einstellungen → Erscheinungsbild & Stil → Grafikeffekte**. Im Akkubetrieb steht das Wasser still, außer Sie wählen es dort anders.
- **Klicken Sie mit der rechten Maustaste** auf den Desktop, die Taskleiste oder eine Datei, um zu sehen, was Sie damit tun können.

## Sprachen

Öffnen Sie **Sprachen** im Startmenü, unter **Einstellungen → Sprache & Zeit → Sprachen und Schreiben** oder unter **Willkommen → Tastatur → Sprachen**.

1. Drücken Sie **Sprache hinzufügen** und suchen Sie danach, zum Beispiel „Chinesisch“, „pinyin“ oder „中文“.
2. Kreuzen Sie an, was Sie davon möchten: Schreiben, die Texte in Menüs und Fenstern, Rechtschreibprüfung, Lesen mit „Text kopieren“. Die Größen zeigen, was heruntergeladen werden muss. Dafür brauchen Sie das Internet und Ihr Passwort.
3. Drücken Sie Windows+Leertaste, bis der Name erscheint, und schreiben Sie. Die Taskleiste zeigt, in welcher Sprache Sie gerade schreiben.

| So schreiben Sie | Tun Sie das |
|---|---|
| Chinesisch (vereinfacht) | Tippen Sie Pinyin, etwa `nihao`. Die Leertaste nimmt das erste Wort, eine Zahl ein anderes |
| Chinesisch (traditionell) | Taiwan: die Zhuyin-Tasten, Cangjie oder Pinyin. Hongkong: Cangjie, Quick oder Jyutping. Sie wählen das beim Hinzufügen |
| Kantonesisch | Jyutping, etwa `neihou` |
| Japanisch | Tippen Sie `nihon`, wählen Sie mit der Leertaste und drücken Sie Enter |
| Koreanisch | Die Tasten liegen wie auf einer koreanischen Tastatur |
| Vietnamesisch | Telex: `tieengs` ergibt „tiếng“ |

- **Für den ganzen Desktop in einer anderen Sprache** drücken Sie daneben **Für den Desktop** und melden Sie sich ab und wieder an. Die wenigen Apps von Vatayana selbst (Willkommen, Updates und so weiter) gibt es auf Englisch, Deutsch, Spanisch, Französisch und vereinfachtem Chinesisch. In anderen Sprachen bleiben sie englisch.
- **Um eine Sprache zu entfernen,** drücken Sie **Entfernen**. Was mit Vatayana kam oder von einer anderen Sprache noch gebraucht wird, bleibt.
- Es ist Platz für vier Tastaturbelegungen gleichzeitig. Chinesisch, Japanisch, Koreanisch und Vietnamesisch zählen nicht mit.
- War Firefox offen, starten Sie ihn neu, damit er die neue Rechtschreibprüfung kennt. In Windows-Apps können Sie schreiben, nachdem Sie sich einmal ab- und wieder angemeldet haben.

## Praktische Tasten

| Tasten | Was sie tun |
|---|---|
| Windows | Startmenü |
| Alt+Tab | Fenster wechseln |
| Windows+E | Dateien |
| Windows+I | Einstellungen |
| Windows+S, oder Windows+Q | Suchen |
| Windows+L | Bildschirm sperren |
| Windows+D | Desktop anzeigen |
| Windows+Oben, Unten, Links oder Rechts | Fenster andocken, groß machen oder ablegen |
| Windows+Strg+D | Neuer Desktop |
| Windows+Strg+Links, oder Rechts | Nächster Desktop |
| Windows+Strg+F4 | Diesen Desktop schließen. Seine Fenster kommen auf den daneben |
| Windows+Pos1 | Alle anderen Fenster ablegen und wieder holen |
| Windows+A | Schnelleinstellungen hinter dem kleinen Pfeil: Bildschirme, Drucker, USB-Laufwerke und mehr |
| Windows+N | Benachrichtigungen |
| Windows+X | Was ein Rechtsklick auf Start zeigt |
| Windows+T | Zur Taskleiste. Weiter geht es mit den Pfeiltasten |
| Windows+Plus, oder Minus | Bildschirmlupe. Windows+Esc beendet sie |
| Windows+U | Barrierefreiheit |
| Windows+Pause | Über diesen Computer |
| Windows+V | Was Sie vorher kopiert haben |
| Druck, oder Windows+Umschalt+S | Bild von einem Teil des Bildschirms |
| Windows+Umschalt+R | Einen Teil des Bildschirms aufnehmen; dieselben Tasten beenden die Aufnahme |
| Windows+Umschalt+T | Text aus einem Bild oder Video kopieren. Tabellen bleiben Tabellen, und QR-Codes werden auch gelesen |
| Windows+. | Emojis |
| Windows+Leertaste | Nächste Sprache zum Schreiben |
| Windows+Strg+O | Bildschirmtastatur |
| Strg+Umschalt+Esc | Sehen, was läuft, und schließen, was hängt |

## Dateien

- In **Dateien** sind Ihre Dokumente, Bilder und Downloads. Ihre eigenen Ordner stehen unter **Persönlicher Ordner**.
- **USB-Sticks** erscheinen links, wenn Sie sie einstecken. Drücken Sie den Auswerfen-Knopf neben dem Namen, bevor Sie einen abziehen. Auch wenn das Kopieren fertig ist, kann der letzte Rest noch unterwegs sein.
- **Gelöschte Dateien** kommen in den Papierkorb. Klicken Sie dort eine Datei mit der rechten Maustaste an, um sie zurückzulegen.
- **OneDrive:** Öffnen Sie **OneDrive in Dateien** im Startmenü und melden Sie sich an. Sie bekommen einen OneDrive-Ordner, den jede App benutzen kann. Dieselbe App zeigt, ob alle Ihre Änderungen gesendet sind und wie viel Platz belegt ist.

### Ihre Dateien aus Windows

- Ist Windows auf diesem Computer oder haben Sie seine Festplatte angesteckt, öffnen Sie **Dateien aus Windows** im Startmenü. Es kopiert Dokumente, Bilder, Musik, Videos, Desktop, Downloads und Lesezeichen der Person, die Sie wählen. Das Windows-Laufwerk wird nur gelesen, und nichts, was Sie hier haben, wird ersetzt. Gibt es schon eine andere Datei mit demselben Namen, bleiben beide. Sie sehen, was in jedem Ordner ist und wie groß er ist, und haken an, was Sie möchten.
- Dateien, um die sich OneDrive kümmert, lassen sich von hier aus nicht öffnen. Holen Sie sie mit **OneDrive in Dateien**.
- Ein Laufwerk, das mit BitLocker oder der Geräteverschlüsselung gesperrt ist, kann nicht gelesen werden. Schalten Sie das zuerst in Windows aus, oder kopieren Sie Ihre Dateien dort auf ein USB-Laufwerk.
- **Lesezeichen** kommen als Datei in „Dokumente“ an. Drücken Sie in Firefox Strg+Umschalt+O, dann **Importieren und Sichern** und **Lesezeichen von HTML importieren**. Passwörter werden nicht kopiert: Melden Sie sich beim Konto Ihres Browsers an, oder geben Sie sie neu ein.

### Andere Computer bei Ihnen zu Hause

- Die Firewall lässt zu, dass Drucker im selben Netzwerk gefunden werden.
- Windows-Computer erscheinen in „Dateien“ unter **Netzwerk**, sobald Sie Vatayana gesagt haben, dass das Ihr eigenes Netzwerk ist. Bis dahin gilt jedes Netzwerk als öffentlich, und die Firewall hält sie draußen und verrät ihnen den Namen dieses Computers nicht. Öffnen Sie **Netzwerk**, dann **Firewall**, und drücken Sie auf **Mein Zuhause**. Dort sehen Sie auch, was draußen blieb, und können es zu Hause hereinlassen. Um einen freigegebenen Ordner zu öffnen, drücken Sie in **Dateien** Strg+L und tippen Sie `smb://` und die Adresse des anderen Computers, etwa `smb://192.168.1.20`. In Windows zeigt `ipconfig` in der Eingabeaufforderung sie als IPv4-Adresse.

## Apps bekommen

- **App Store:** Fangen Sie hier an und wählen Sie den **Flatpak-Store** oder den **Snap-Store**. Zum Suchen tippen Sie zuerst einen Namen ein. Drücken Sie „Installieren“, und die neue App erscheint von selbst im Startmenü. Unter **Willkommen → Apps** wählen Sie, welchen Store die Eingabetaste öffnet, oder beide zusammen. Direkt zu einem kommen Sie mit einem Rechtsklick auf das Symbol des App Stores.
- **Windows-Programme (.exe und .msi):** Doppelklicken Sie auf die Datei. Viele funktionieren, aber nicht alle. Spiele mit Anti-Cheat und Programme, die eigene Treiber brauchen, meist nicht. Gibt es eine Fassung für dieses System, bietet Vatayana sie zuerst an.
- **Dateien für Linux:** Eine Website bietet vielleicht mehrere an. Sehen Sie zuerst im App Store nach: Apps von dort aktualisieren sich selbst. Brauchen Sie eine Datei, nehmen Sie die, die auf **.deb** endet. Doppelklicken Sie darauf, und der App Store installiert sie. Eine Datei, die auf **.AppImage** endet, wird nicht installiert: Doppelklicken Sie darauf, und die App läuft. Öffnen Sie nur Dateien von Websites, denen Sie vertrauen.
- **Eine App entfernen** Sie im App Store unter **Installierte Apps**. Das geht auch mit denen, die bei Vatayana dabei waren. Windows-Programme entfernen Sie unter **Willkommen → Apps** neben **Windows-Programme**.

## Word, Excel und PowerPoint

Öffnen Sie **Willkommen** und wählen Sie **Office**, um die Möglichkeiten zu vergleichen.

- **LibreOffice** ist schon installiert. Es öffnet und speichert Office-Dateien, auch ohne Internet.
- **Word**, **Excel**, **PowerPoint** und **Outlook** im Startmenü öffnen Microsofts eigene Web-Versionen. Sie brauchen das Internet und ein Microsoft-Konto. Sie erscheinen nur, wenn Sie beim Installieren **Windows and Office** angekreuzt haben. Unter **Willkommen → Office** können Sie sie später ein- oder ausblenden.
- Klicken Sie auf eine E-Mail-Adresse, und eine neue Nachricht beginnt, in Thunderbird, falls es installiert ist. Wenn Sie lieber Outlook oder Gmail nehmen, öffnen Sie **E-Mail-Links** im Startmenü.
- Wenn sich ein Programm von selbst schließt, sagt das eine Meldung. War der Arbeitsspeicher voll, schließen Sie Tabs und Programme, die Sie nicht brauchen, bevor Sie es erneut öffnen.
- **Office auf diesem Computer** richtet das vollständige Desktop-Office in einem versteckten Windows ein. Es braucht Ihre eigenen Lizenzen für Windows 11 Pro und Microsoft 365 und einen recht starken Computer. Nur das Konto eines Administrators kann es einrichten. Danach können Sie auch andere Programme, die Sie in diesem Windows installiert haben, ins Startmenü aufnehmen und festlegen, wie viel Arbeitsspeicher es bekommt.

## Anmelden

- **PIN:** Öffnen Sie **Anmeldeoptionen**. Mit der PIN können Sie sich anmelden und entsperren. Für Änderungen am System brauchen Sie weiter Ihr Passwort.
- **Fingerabdruck:** Hat der Computer einen Leser, der mit Linux funktioniert, fügen Sie dort auch einen Finger hinzu. Berühren Sie auf dem Sperrbildschirm einfach den Leser. Reagiert er nicht, drücken Sie zuerst eine Taste. Drücken Sie auf dem Anmeldebildschirm Enter, ohne etwas einzutippen, und berühren Sie dann den Leser.
- **Ihr Passwort funktioniert immer**, auch nach zu vielen falschen PINs.

### Wenn Sie Ihr Passwort vergessen haben

Sie können beim Starten des Computers ein neues festlegen. Dieser Teil ist zum Teil auf Englisch.

1. Schalten Sie ein und drücken Sie immer wieder F4 (oder halten Sie Umschalt gedrückt), bis ein Menü erscheint. Wählen Sie die Zeile, die mit **Erweiterte Optionen** (oder **Advanced options**) beginnt, und dann die erste Zeile mit **recovery mode**. Eine verschlüsselte Festplatte fragt dann nach ihrem eigenen Passwort.
2. Wählen Sie im nächsten Menü **vatayana-password**. Erlauben Sie das Schreiben auf die Festplatte und wählen Sie Ihren Namen.
3. Tippen Sie das neue Passwort zweimal, nur mit Buchstaben ohne Akzente und Umlaute sowie Ziffern. Lassen Sie den Computer dann neu starten.

- **Ihre Dateien bleiben, wie sie sind.** Auch eine PIN oder ein Finger funktioniert weiter. Kennt vielleicht jemand anderes die PIN, ändern Sie sie in den **Anmeldeoptionen**.
- **Passwörter, die KDE gespeichert hat, brauchen weiter das alte Passwort.** Wissen Sie es nicht mehr, sind sie verloren. Damit nicht mehr danach gefragt wird, öffnen Sie **Dateien**, drücken Sie Strg+H und löschen Sie den Ordner `.local/share/kwalletd` in Ihrem eigenen Ordner. Starten Sie dann neu.
- **Jeder, der den Computer in der Hand hat, kann das auch**, oder die Festplatte auf andere Weise lesen. Nur eine verschlüsselte Festplatte verhindert das: siehe **Verschlüsselung** weiter unten.

## Auf einem Laptop

- **Klappen Sie den Deckel zu,** geht der Laptop in den Standby, ob mit oder ohne Netzteil. Ist ein weiterer Bildschirm angeschlossen, bleibt er an. Zum Aufwecken brauchen Sie Ihre PIN, Ihren Finger oder Ihr Passwort.
- **Wird der Akku leer,** kommt bei 10 % eine Meldung. Bei 5 % zählt eine zweite eine Minute herunter, dann geht der Laptop in den Standby. Ihre Arbeit bleibt so nur ein paar Stunden erhalten, denn auch der braucht ein wenig Strom. Speichern Sie also, und schließen Sie ihn bald an.
- **Möchten Sie immer sehen, wie voll der Akku ist,** klicken Sie mit der rechten Maustaste auf den Akku in der Taskleiste und wählen Sie **Prozentualen Ladestand auf Symbol anzeigen, wenn nicht voll geladen**.
- **Bei 80 % mit dem Laden aufzuhören** schont den Akku: Öffnen Sie **Einstellungen → Energieverwaltung → Erweiterte Einstellungen einrichten** und suchen Sie **Ladebegrenzung**. Sie steht nur da, wenn dieses System das mit Ihrem Laptop kann. Mit einem Acer geht es noch nicht: Acers eigene App in Windows kann es.
- **Online über ein Handy?** Öffnen Sie **Updates** und drücken Sie **Einschalten** neben **Über ein Handy oder mit begrenztem Datenvolumen online?** Dann wird über diese Verbindung nichts von selbst heruntergeladen. Viele Android-Handys werden auch so erkannt, iPhones aber nicht.

## Ihr Handy

Ihr Handy und dieser Computer können über **KDE Connect** zusammenarbeiten, eine kostenlose App ohne Konto.

1. Installieren Sie **KDE Connect** auf dem Handy, aus Google Play oder Apples App Store.
2. Verbinden Sie das Handy mit demselben WLAN wie diesen Computer.
3. Öffnen Sie hier **Willkommen**, und drücken Sie neben **Verbinden Sie Ihr Handy** auf **Verbinden**. Beim ersten Mal werden Sie gefragt, ob das Ihr eigenes Netzwerk ist, und nach Ihrem Passwort, damit Handys durch die Firewall kommen.
4. Wählen Sie das Handy in der Liste, und bitten Sie es um die Kopplung. Nehmen Sie auf dem Handy an, wenn beide denselben Code zeigen.

- **Mit Android:** Benachrichtigungen und SMS hier sehen und beantworten, Dateien in beide Richtungen senden, Kopiertes teilen, das Handy als Touchpad nutzen, und die Musik anhalten, wenn es klingelt.
- **Mit einem iPhone:** Dateien, Fotos und Kopiertes senden, und es als Touchpad nutzen. Das geht nur, solange KDE Connect auf dem iPhone geöffnet ist. Benachrichtigungen und Nachrichten darf es bei Apple nicht weitergeben.
- **Nur zu Hause.** In jedem anderen Netzwerk hält die Firewall Handys draußen, und WLANs in Cafés, Hotels und Universitäten trennen die Geräte meist auch voneinander. Nehmen Sie nie ein Handy an, das Sie nicht kennen.
- **Wird das Handy nicht gefunden,** prüfen Sie, ob es mobile Daten, ein VPN oder das Gäste-WLAN nutzt. In **Netzwerk** muss dieses Netzwerk unter **Firewall** als Zuhause eingestellt sein.

## Updates

Vatayana aktualisiert sich selbst:

- **Sicherheitskorrekturen** werden jeden Tag installiert.
- **Apps** werden jeden Tag aktualisiert: die mitgelieferten, etwa Musik und Videos, und die aus dem App Store.
- **Vatayanas eigene Teile** (Startmenü, Aussehen und Apps wie diese) werden jeden Tag geprüft.

Sie warten, solange ein Laptop im Akkubetrieb läuft oder das Datenvolumen der Verbindung begrenzt ist, etwa bei einem Handy. **Updates** sagt das dann. Nach einer Woche werden sie auch im Akkubetrieb installiert, wenn der Akku mindestens 40 % hat. Bei begrenztem Datenvolumen warten sie höchstens einen Monat.

Andere Korrekturen für das System warten auf Sie. Einmal in der Woche sagt das eine Nachricht, wenn es welche gibt. Drücken Sie darin auf **Updates öffnen** und dann auf **Jetzt aktualisieren**.

Um alles sofort zu bekommen, öffnen Sie **Updates** im Startmenü und drücken Sie **Jetzt aktualisieren**. Werden Sie danach um einen Neustart gebeten, speichern Sie Ihre Arbeit und starten Sie neu, wann es Ihnen passt. Der **Updateverlauf** weiter unten zeigt, was wann aktualisiert wurde.

Diese Version von Vatayana bekommt Sicherheitskorrekturen bis **April 2029**. Sie bietet den Umstieg auf das nächste Ubuntu nicht von selbst an, weil dabei etwas kaputtgehen könnte.

## Ihre Sachen schützen

- **Wiederherstellungspunkte** sind Kopien des *Systems*, zu denen Sie zurückkehren können, wenn eine Änderung schiefgeht. Hat die Festplatte mindestens 100 GB und viel freien Platz, speichert Vatayana jede Woche einen und behält die letzten zwei. Wird die Festplatte voll, nimmt es sie wieder weg. Erstellen Sie vor jeder großen Änderung selbst einen. Ihre eigenen Dateien sind nicht dabei.
- **Ihre eigenen Dateien** brauchen auch eine Sicherung. Stecken Sie ein externes Laufwerk mit mindestens 64 GB an, und Vatayana fragt einmal, ob es dafür benutzt werden soll. Später öffnen Sie **Sicherung** im Startmenü. Von da an werden Ihre Dateien kopiert, wenn dieses Laufwerk angesteckt ist, höchstens einmal am Tag. Ältere Fassungen werden aufgehoben, und was sonst auf dem Laufwerk ist, bleibt. Versteckte Dateien, OneDrive und die eigenen Daten der Apps werden nicht kopiert.
- **Um Dateien zurückzubekommen,** öffnen Sie **Sicherung** bei angestecktem Laufwerk und drücken Sie **Dateien zurückholen**. Das geht auch auf einem anderen Computer mit Vatayana. Suchen Sie nach dem Namen, oder sehen Sie die Ordner eines früheren Tages durch. Wählen Sie eine Version, sehen Sie sie an, und drücken Sie **Zurückholen**.
- Die Sicherung selbst ist nicht verschlüsselt. Bewahren Sie das Laufwerk an einem sicheren Ort auf, und lassen Sie es nicht immer angesteckt.
- Holen Sie Apps aus dem App Store. Seien Sie bei allem anderen vorsichtig, das nach Ihrem Passwort fragt.

### Verschlüsselung

Ein verschlüsselter Computer fragt bei jedem Start nach einem **Festplattenpasswort**. Ohne es kann niemand die Festplatte lesen. Solange der Computer an ist, schützt es ihn nicht.

- **Einschalten:** Setzen Sie beim Installieren den Haken bei **Diesen Computer verschlüsseln**.
- **Schon ohne installiert?** Sichern Sie Ihre Dateien, installieren Sie neu mit dem Haken und holen Sie Ihre Dateien zurück.
- **Niemand kann helfen, wenn Sie das Festplattenpasswort verlieren.** Öffnen Sie deshalb gleich nach dem Installieren **Verschlüsselung** und machen Sie einen **Wiederherstellungsschlüssel**: 48 Ziffern, die die Festplatte auch öffnen.
- **Bewahren Sie den Wiederherstellungsschlüssel nicht beim Computer auf.** Schreiben Sie ihn auf, drucken Sie ihn oder speichern Sie ihn auf einem USB-Laufwerk. Ein neuer ersetzt den alten.
- **Um das Festplattenpasswort zu ändern,** öffnen Sie ebenfalls **Verschlüsselung**. Es ist nicht das Passwort, mit dem Sie sich anmelden.
- **Beim Start** hat die Tastatur die Belegung, die Sie beim Installieren gewählt haben. Benutzen Sie nur Buchstaben ohne Akzente und Umlaute, Ziffern und Zeichen.
- **Wenn Sie die Festplatte von Hand aufteilen,** machen Sie zuerst eine Partition von 4 GB für `/boot`: ext4, nicht verschlüsselt. Dann eine verschlüsselte für `/`. Die anderen Wege machen das von selbst.
- **Um nur einige Dateien zu verschlüsseln,** öffnen Sie **Verschlüsselung** und erstellen Sie einen **gesperrten Ordner**. Er öffnet sich mit einem eigenen Passwort.

## Wenn etwas nicht klappt

| Problem | Versuchen Sie das |
|---|---|
| **Das Internet geht nicht** | Öffnen Sie **Netzwerk**. Es sagt, was nicht stimmt und wie Sie es beheben. Um herauszufinden, was es langsam macht, öffnen Sie dort **Verbindung messen**. **Dieses WLAN teilen** zeigt das Passwort und einen Code für die Handykamera. |
| **Eine App hängt** | Drücken Sie Strg+Umschalt+Esc, klicken Sie auf die App und dann auf **Anwendung beenden**. |
| **Desktop oder Taskleiste sind weg** | Warten Sie eine Minute. Kommen sie nicht wieder, drücken Sie Strg+Alt+Entf, melden Sie sich ab und wieder an. Fehlen sie immer noch, drücken Sie Windows+R, öffnen Sie **Willkommen bei Vatayana**, wählen Sie **Aussehen** und klicken Sie auf Ihre Anordnung. Das baut eine neue Taskleiste. |
| **Alles ist eingefroren** | Warten Sie eine Minute. Halten Sie dann den Einschaltknopf zehn Sekunden lang gedrückt und starten Sie neu. Was Sie gespeichert hatten, ist noch da. |
| **Eine App hat sich von selbst geschlossen** | Vielleicht war der Arbeitsspeicher voll. Benutzen Sie weniger Apps oder Browser-Tabs gleichzeitig. |
| **Die Festplatte ist fast voll** | Öffnen Sie **Speicherplatz**, um zu sehen, was den Platz braucht. Leeren Sie den Papierkorb und entfernen Sie Apps, die Sie nicht benutzen. |
| **Mit dem USB-Stick bleibt der Bildschirm schwarz oder ist verzerrt** | Starten Sie noch einmal davon und wählen Sie **Vatayana (safe graphics)**. |
| **Das WLAN im Café oder Hotel geht nicht** | Vielleicht müssen Sie sich dort zuerst auf einer Seite anmelden. Drücken Sie den Knopf in der Meldung dazu, oder öffnen Sie **Netzwerk** und drücken Sie **Anmeldeseite öffnen**. |
| **Gar kein WLAN** | Schließen Sie ein Kabel an, oder teilen Sie das Internet Ihres Handys über USB. Öffnen Sie dann **Treiber** im Startmenü und installieren Sie, was es vorschlägt. |
| **Der Computer ist langsam** | Suchen Sie in den **Einstellungen** nach **Animationen** und stellen Sie sie schneller ein. Suchen Sie dann nach **Arbeitsflächen-Effekte** und schalten Sie **Verwischen** aus. Mit weniger als 5 GB Arbeitsspeicher geschieht beides von selbst. Öffnen Sie weniger Browser-Tabs gleichzeitig. Hat der Computer noch eine Festplatte, hilft eine SSD an ihrer Stelle am meisten. |
| **Eine NVIDIA-Grafikkarte ist langsam** | Öffnen Sie **Treiber** im Startmenü und wählen Sie den empfohlenen NVIDIA-Treiber. |
| **Manche Buchstaben schreiben Zahlen** | Auf kleinen Laptops sind sie zugleich ein Ziffernblock. Drücken Sie Num, oft zusammen mit Fn. Damit es aus bleibt, wählen Sie unter **Einstellungen → Tastatur → Zahlenblock beim Plasma-Start** die Option **Ausschalten**. |
| **Eine Sondertaste am Laptop tut nichts** | Versuchen Sie es zuerst zusammen mit Fn. Wenn das nicht hilft, öffnen Sie **Einstellungen → Tastatur → Taste anlernen**, drücken Sie die Taste, wenn Sie dazu aufgefordert werden, und wählen Sie, was sie tun soll. Kommt von der Taste nichts an, steht auch das dort, und was Sie noch versuchen können. |
| **Kein Ton** | Klicken Sie auf den Lautsprecher in der Taskleiste und wählen Sie einen anderen Ausgang. |
| **Der Drucker wird nicht gefunden** | Schalten Sie ihn ein und verbinden Sie ihn mit demselben WLAN. Öffnen Sie dann **Einstellungen**, suchen Sie nach **Drucker** und drücken Sie **Drucker hinzufügen**. |
| **Ein Update hat etwas kaputt gemacht** | Öffnen Sie **Wiederherstellungspunkte** und kehren Sie zu einem von vorher zurück. Liegt es an Vatayanas eigenen Teilen, öffnen Sie **Updates** und drücken Sie **Zurückkehren**. Diese Version kommt nicht von selbst wieder, aber die nächste wird wie gewohnt installiert. Möchten Sie sie doch wieder, öffnen Sie noch einmal **Updates** und drücken Sie **Installieren**. |
| **Er startet nicht, oder der Bildschirm bleibt schwarz** | Siehe unten. |

### Wenn er nicht mehr startet

Versuchen Sie das der Reihe nach:

1. **Noch einmal starten.** Halten Sie den Einschaltknopf zehn Sekunden lang gedrückt und schalten Sie dann ein. Nach einem Stromausfall kann die Prüfung der Festplatte einige Minuten dauern.
2. **Die Version von vor dem letzten Update benutzen.** Schalten Sie ein und drücken Sie immer wieder F4 (oder halten Sie Umschalt gedrückt), bis ein Menü erscheint. Wählen Sie die Zeile, die mit **Erweiterte Optionen** (oder **Advanced options**) beginnt, und dann die zweite Versionsnummer, ohne „recovery mode“. Klappt das, benutzen Sie sie, bis ein Update das Problem behebt.
3. **Mit einfacher Grafik starten.** Wählen Sie im selben Menü eine Zeile mit **recovery mode** und dann **resume**. Kommt der Desktop, öffnen Sie **Treiber** im Startmenü und wählen Sie einen anderen Grafiktreiber.
4. **Zu einem Wiederherstellungspunkt zurückkehren.** Starten Sie vom USB-Stick, öffnen Sie **Wiederherstellungspunkte**, wählen Sie die Festplatte dieses Computers und dann einen Punkt. Eine verschlüsselte Festplatte fragt nach ihrem Passwort.
5. **Ihre Dateien retten.** Der Desktop auf dem USB-Stick funktioniert, also können Sie sie mit **Dateien** auf eine andere Festplatte kopieren.

Hilft das nicht, [beschreiben Sie das Problem hier](https://github.com/Monoid13/VatayanaOS/issues). Schreiben Sie, was Sie getan haben, was passiert ist und welcher Computer es ist.

## Vatayana wieder entfernen

Kopieren Sie Ihre Dateien zuerst auf eine andere Festplatte.

**Wenn kein Windows daneben ist:** Starten Sie den Computer von einem USB-Stick mit einem anderen System (für Windows erstellt ihn Microsofts Media Creation Tool), und lassen Sie dessen Installationsprogramm Vatayana ersetzen.

**Wenn Sie das Windows daneben behalten möchten,** tun Sie das in Windows, in dieser Reihenfolge:

1. Ist das Laufwerk verschlüsselt, speichern Sie den Wiederherstellungsschlüssel außerhalb dieses Computers.
2. Suchen Sie nach **cmd**, klicken Sie mit der rechten Maustaste auf **Eingabeaufforderung** und wählen Sie **Als Administrator ausführen**. Tippen Sie `bcdedit /set {fwbootmgr} displayorder {bootmgr} /addfirst` und drücken Sie Enter. Das setzt Windows an die erste Stelle.
3. Starten Sie neu. **Machen Sie nur weiter, wenn Windows von selbst startet, ohne das Menü von Vatayana.** Auf einem älteren Computer mit BIOS wird es das nicht: Dort muss zuerst der Startcode von Windows von einem Windows-USB-Stick aus wiederhergestellt werden (`bootrec /fixmbr`).
4. Öffnen Sie die Eingabeaufforderung noch einmal so, und führen Sie diese vier Zeilen aus. Sie entfernen die Startdateien von Vatayana und legen die von Windows wieder dorthin, wo Computer zuletzt nachsehen:
   - `mountvol S: /S`
   - `copy /y S:\EFI\Microsoft\Boot\bootmgfw.efi S:\EFI\Boot\bootx64.efi`
   - `rd /s /q S:\EFI\ubuntu`
   - `mountvol S: /D`
5. Öffnen Sie die **Datenträgerverwaltung**. Klicken Sie mit der rechten Maustaste auf die Partition von Vatayana und wählen Sie **Volume löschen**. Es ist die, die so groß ist wie der Platz, den Sie geschaffen haben, und keinen Buchstaben hat. Lassen Sie die, die **EFI-Systempartition** und **Wiederherstellungspartition** heißen.
6. Klicken Sie mit der rechten Maustaste auf **C:** und wählen Sie **Volume erweitern**, um den Platz zurückzubekommen.
