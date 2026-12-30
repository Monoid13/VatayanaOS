# Manuel de Vatayana

Comment installer Vatayana, l'utiliser tous les jours et résoudre les problèmes courants. Dans Vatayana, il est aussi dans le menu Démarrer : cherchez **Manuel**.

## L'installer

Il vous faut le fichier de Vatayana (.iso) et une clé USB de 8 Go.

**Vous gardez Windows ?** Allez d'abord à **Windows et Vatayana ensemble**.

### 1. Préparer la clé USB

**Cela efface la clé.** Il vous faut aussi votre mot de passe Windows, pas seulement le code PIN.

1. Branchez-la sur n'importe quel ordinateur.
2. Ouvrez [balenaEtcher](https://etcher.balena.io/).
3. Choisissez le fichier de Vatayana, puis la clé. Lancez.

### 2. Démarrer avec la clé

1. Branchez-la sur l'ordinateur à utiliser, et redémarrez.
2. Appuyez sur la touche du menu de démarrage : F12, F9, F8 ou Échap.
3. Choisissez la clé USB.
4. Choisissez **Try or Install Vatayana**.
5. Essayez le Wi-Fi et le son. Rien n'est encore modifié.

### 3. Installer

**« Effacer le disque » supprime tout, Windows aussi. Copiez d'abord vos fichiers sur un autre disque.**

1. Dans **Bienvenue**, appuyez sur **Installer**.
2. Répondez aux questions.
3. Sur la page **Partitions**, choisissez **Effacer le disque**.
4. Sur un portable, cochez **Chiffrer cet ordinateur**.
5. À la fin, redémarrez et retirez la clé.

Ordinateur chiffré ? Créez maintenant une **clé de récupération** : voir **Chiffrement**, plus bas.

### Si la clé ne marche pas

| Problème | Faites ceci |
|---|---|
| L'ancien système démarre | Redémarrez, et appuyez plus tôt sur la touche. L'écran indique parfois laquelle. |
| L'écran est noir ou brouillé | Redémarrez, et choisissez **Vatayana (safe graphics)**. |

### L'installer sur un disque externe

Prenez un SSD de 32 Go ou plus, pas une clé USB.

**Débranchez d'abord le disque de l'ordinateur, si vous le pouvez. Sinon, choisissez avec soin.**

1. En haut de la page **Partitions**, choisissez le disque externe.
2. Choisissez **Effacer le disque**. Cela efface tout ce disque.
3. Vous voyez **Emplacement du chargeur de démarrage** ? Choisissez-y aussi le disque externe.
4. Pour l'utiliser, branchez-le et choisissez-le dans le menu de démarrage.

## Windows et Vatayana ensemble

Vous pouvez garder les deux. Faites ces quatre parties dans l'ordre.

### 1. Dans Windows : vérifier le chiffrement

**Copiez d'abord vos fichiers importants sur un autre disque.**

1. Dans les Paramètres de Windows, cherchez **Chiffrement de l'appareil** ou **BitLocker**.
2. Désactivé ? Passez à la partie 2.
3. Activé ? Trouvez votre clé de récupération : account.microsoft.com/devices/recoverykey.
4. Enregistrez-la en dehors de cet ordinateur.
5. Désactivez le chiffrement, et attendez la fin.

Vous pourrez en général le réactiver plus tard. Pour le laisser activé, voir **Si Windows reste chiffré**.

### 2. Dans Windows : désactiver le démarrage rapide

1. Ouvrez **Panneau de configuration → Options d'alimentation**.
2. Cliquez sur **Choisir l'action des boutons d'alimentation**.
3. Cliquez sur **Modifier des paramètres actuellement non disponibles**.
4. Décochez **Activer le démarrage rapide**, et enregistrez.

### 3. Dans Windows : faire de la place

1. Clic droit sur Démarrer, puis ouvrez **Gestion des disques**.
2. Clic droit sur **C:**, puis choisissez **Réduire le volume**.
3. Tapez 100000, pour 100 Go. Le minimum est 40000.
4. Réduisez. Laissez vide le nouvel espace.
5. Choisissez **Arrêter**, pas la veille ni la veille prolongée.

### 4. Installer Vatayana

**Ne choisissez jamais « Effacer le disque » ici : cela supprime Windows.**

1. Démarrez avec la clé USB, comme ci-dessus.
2. Dans **Bienvenue**, appuyez sur **Installer**. S'il y a un avertissement, lisez-le d'abord.
3. Sur la page **Partitions**, choisissez **Remplacer une partition**.
4. Dans la barre **Actuel**, cliquez sur l'espace vide.
5. Lisez le **Résumé**. Il ne doit supprimer aucune partition.
6. À la fin, redémarrez et retirez la clé.

### Utiliser les deux

- **À chaque démarrage,** choisissez dans le menu. Après 10 secondes, il démarre Vatayana.
- **Vers Windows :** cherchez **Redémarrer sous Windows** dans le menu Démarrer.
- **Vers Vatayana :** dans Windows, redémarrez simplement.
- **Vos fichiers Windows** sont dans **Fichiers**, sous **Périphériques**. Windows ne peut pas ouvrir ceux de Vatayana.

### Si Windows reste chiffré

**Dans le programme d'installation, ne choisissez jamais la partie appelée « BitLocker » : cela supprime Windows.**

- Enregistrez d'abord la clé de récupération en dehors de cet ordinateur.
- Faites de la place dans Windows, comme ci-dessus.
- Démarrez Windows depuis le menu de Vatayana, avec **Redémarrer sous Windows**, ou depuis le menu de démarrage de l'ordinateur.
- Il demande la clé de récupération à chaque fois depuis le menu de Vatayana ? Utilisez une des autres façons.

### Si Windows démarre sans rien demander

Une grande mise à jour de Windows peut en être la cause.

1. Ouvrez le menu de démarrage : F12, F9, F8 ou Échap.
2. Choisissez **ubuntu** : c'est Vatayana. Absent ? Choisissez le nom du disque.
3. Dans Vatayana, ouvrez **Bienvenue** et choisissez **Applis**.
4. Appuyez sur **Rétablir**.

### Si quelque chose ne va pas

| Problème | Faites ceci |
|---|---|
| Les fichiers Windows s'ouvrent, mais ne se modifient pas | Désactivez le démarrage rapide, comme ci-dessus. |
| Windows demande une clé de récupération BitLocker | Tapez celle que vous avez enregistrée. |
| Windows dit que votre code PIN n'est pas disponible | Connectez-vous avec le mot de passe. Configurez ensuite le code PIN à nouveau : **Paramètres → Comptes → Options de connexion**. N'effacez jamais le TPM pour cela : d'autres clés seraient perdues aussi. |
| L'heure est fausse au printemps ou en automne | Mettez-vous en ligne une minute. |
| L'heure est fausse, et Windows est à l'heure universelle (UTC) | Dans Vatayana, ouvrez **Terminal** et lancez `sudo timedatectl set-local-rtc 0`. |
| Il n'y a pas de **Redémarrer sous Windows** | Redémarrez, et choisissez Windows dans le menu. |
| **Rétablir** ne suffit pas | Placez **ubuntu** en premier dans les réglages du micrologiciel de l'ordinateur. |
| Un Acer n'a pas de menu de démarrage | Appuyez sur F2 pendant le démarrage. Sous **Main**, activez **F12 Boot Menu**. |
| Un Acer oublie **ubuntu** | Appuyez sur F2 et définissez un mot de passe superviseur. Choisissez ensuite `EFI/ubuntu/shimx64.efi` sous **Security → Select an UEFI file as trusted**. |
| Le programme d'installation ne montre pas le disque | Intel RST (RAID, Optane) le cache peut-être. Ne passez pas simplement à AHCI : Windows pourrait ne plus démarrer. Enregistrez la clé de récupération, et lisez [ce qu'Ubuntu dit de RST](https://documentation.ubuntu.com/desktop/en/latest/reference/intel-rst-during-ubuntu-installation/) (en anglais). |
| Les réglages du micrologiciel indiquent **VMD** | Laissez-le activé. Vatayana peut utiliser ces disques. |

## Où est-ce ?

Ce que vous connaissez de Windows, et où le trouver ici. **Bienvenue → Où est-ce ?** a une liste plus longue avec des boutons et une recherche.

| Dans Windows | Ici |
|---|---|
| Panneau de configuration | **Paramètres** (Windows+I) |
| Gestionnaire des tâches | **Gestionnaire des tâches** (Ctrl+Maj+Échap, ou clic droit sur Démarrer) |
| Explorateur de fichiers, Ce PC | **Fichiers** (Windows+E) |
| C: et D: | Il n'y a pas de lettres de lecteur. Les autres disques et les clés USB sont à gauche dans **Fichiers** |
| Corbeille | Sur le bureau, et à gauche dans **Fichiers** |
| Ajouter ou supprimer des programmes | **Boutique d'applications**, sous **Applis installées** |
| Windows Update | **Mises à jour** |
| Sécurité Windows | **Bienvenue → Sécurité** |
| Gestionnaire de périphériques | **Pilotes**. Ce que contient l'ordinateur est dans **Informations système** |
| Gestion des disques | **Disques** |
| Nettoyage de disque | **Espace disque** |
| Restauration du système | **Points de restauration** |
| Bloc-notes | **Éditeur de texte** |
| Paint | **Paint** |
| Impr. écran | La même touche |
| Ctrl+Alt+Suppr | Les mêmes touches : vous pouvez y redémarrer, arrêter ou vous déconnecter |
| Invite de commandes, PowerShell | **Terminal**, avec d'autres commandes que dans Windows |

## Comment faire ?

| Pour | Faites ceci |
|---|---|
| Signer un PDF | Double-cliquez dessus, il s'ouvre dans Firefox. Appuyez sur **Ajouter une signature** en haut, dessinez ou tapez votre nom, placez-le où il faut, et enregistrez le fichier |
| Scanner une page | Allumez le scanner, ouvrez **Scanner**, appuyez sur **Numériser**, et enregistrez la page en PDF ou en image |
| Utiliser un projecteur ou un deuxième écran | Branchez-le, appuyez sur Windows+P, et choisissez |
| Connecter un casque Bluetooth | Gardez le bouton du casque enfoncé jusqu'à ce que son voyant clignote. Cliquez ensuite sur le signe Bluetooth de la barre des tâches, et ajoutez-le comme nouvel appareil |
| Changer le fuseau horaire | Faites un clic droit sur l'horloge de la barre des tâches, ouvrez les réglages de la date et de l'heure, et choisissez le fuseau horaire |
| Prêter le portable à quelqu'un | Ouvrez **Paramètres → Utilisateurs**, et ajoutez un utilisateur de type **Standard**. Fermez ensuite la session. Cette personne a son propre bureau, et ne peut ni ouvrir vos fichiers ni modifier le système |
| Créer un nouveau bureau | Appuyez sur Windows+Tab, et cliquez sur le signe plus en haut. Windows+Ctrl+Gauche et Droite passent de l'un à l'autre |

## Le bureau

- **Menu Démarrer :** appuyez sur la touche Windows. Il montre vos applis épinglées et, juste en dessous, toutes les autres de A à Z. **Toutes les applis** ne montre que la liste complète. Tapez pour chercher des applis, des réglages et des fichiers. Les derniers fichiers ouverts sont derrière **Fichiers récents**.
- **Épingler une appli :** cliquez dessus avec le bouton droit dans le menu Démarrer.
- **Clic droit sur Démarrer** pour le Gestionnaire des tâches, Paramètres, Fichiers et quelques autres.
- **Placer des fenêtres côte à côte :** faites glisser une fenêtre vers le bord de l'écran, ou appuyez sur Windows+Gauche ou Windows+Droite. Le côté libre affiche alors vos autres fenêtres : cliquez sur l'une d'elles pour l'y placer.
- **Trois doigts sur le pavé tactile :** glissez vers le haut pour voir toutes les fenêtres, et vers le bas pour revenir ou afficher le bureau.
- **Plusieurs bureaux :** appuyez sur le bouton à côté de Démarrer, ou sur Windows+Tab, puis sur **+** en haut. Trois doigts vers la gauche ou la droite passent d'un bureau à l'autre, et ils sont toujours là après un redémarrage.
- **Capturer l'écran :** appuyez sur Impr. écran et tracez un cadre. L'image est prête à coller, et aussi enregistrée dans **Images → Copies d'écran**. La même appli, **Outil Capture d'écran**, filme l'écran. Les enregistrements vont dans **Vidéos → Copies d'écran**, au format WebM. Si un programme comme PowerPoint veut du MP4, choisissez-le dans les réglages de l'Outil Capture d'écran, sous **Enregistrement de la vidéo**.
- **Écrire une note rapide :** ouvrez **Éditeur de texte**.
- **Prendre des notes avec des mathématiques :** ouvrez **Notes**. Chaque note est une feuille, et la barre du haut contient tous les signes et toutes les parties d'une formule : un clic les place là où se trouve le curseur. Ctrl+F permet d'en chercher un par son nom. **Tab** va à l'emplacement suivant d'une formule, **Entrée** termine la cellule et **Maj+Entrée** commence une nouvelle ligne, y compris dans une matrice. Dans une dérivée mixte ou des intégrales itérées, elle ajoute une variable. Une cellule avec `=A1+B1` calcule le résultat ; avec une espace, comme dans `= 5`, elle reste telle quelle. **Ctrl+D** recopie la première cellule choisie dans celles du dessous, **Ctrl+R** dans celles d'à côté, et le total des nombres choisis s'affiche sous la feuille. Faites glisser le bord d'une colonne, d'une ligne ou d'une image choisie pour changer sa taille. Les notes sont enregistrées automatiquement dans **Documents → Notes**, et **Exporter** crée un fichier Excel ou une image. Dans le fichier Excel, les formules sont des images.
- **Calculer :** ouvrez **Calculatrice**, ou appuyez sur la touche calculatrice du clavier. Le bouton en haut à gauche mène au calcul scientifique, aux courbes, aux nombres pour programmeurs, aux dates, aux unités et aux devises. En mode **Standard**, chaque étape est calculée aussitôt, comme dans Windows : 2 + 3 × 4 donne 20. En mode **Scientifique**, la multiplication passe avant l'addition, et cela donne 14. **Graphique** trace des courbes, des équations, des aires et des points, avec des curseurs pour des lettres comme a et des tableaux dont une courbe suit les points. **Graphique 3D** trace des courbes dans l'espace et des surfaces : faites glisser pour les tourner, et choisissez **Détails** pour en savoir plus sur la ligne choisie. **Algèbre** résout des équations et calcule dérivées, intégrales, matrices, statistiques, ensembles et plus encore, sans internet : passez sur un symbole pour voir un exemple, et choisissez **Afficher les étapes** pour voir comment on arrive à une réponse. Avec `a := 5` ou `f(x) := x² + 1`, elle garde une valeur ou une fonction, et la flèche vers le haut rappelle les questions précédentes. Vous pouvez aussi demander avec des mots, comme « aire entre x² et x + 2 », ou coller du LaTeX. **Algèbre** connaît aussi les unités et les constantes, comme `60 mph in km/h`, les suites, les tests statistiques, les triangles et d'autres formes, les équations chimiques, les prêts et les dates : les touches sous **Plus** montrent comment faire. Les taux de change viennent de la Banque centrale européenne, et seulement quand vous ouvrez **Devise**.
- **Écrire sans clavier :** ouvrez **Clavier à l'écran**. Il marche avec une souris ou un écran tactile, et il y a aussi un bouton pour lui sur les écrans de connexion et de verrouillage.
- **Écrire en chinois, en japonais ou dans une autre langue :** voir **Langues**, plus bas.
- **Changer l'apparence :** ouvrez **Bienvenue** et choisissez **Apparence**. Il y a trois dispositions, clair et sombre, et huit couleurs. Avec deux écrans ou plus, vous y trouvez aussi **Barre des tâches sur chaque écran**.
- **Arrêter ou autoriser l'eau animée, les animations et les menus translucides :** ouvrez **Paramètres → Apparence & Style → Effets graphiques**. Sur batterie, l'eau reste immobile, sauf si vous en décidez autrement ici.
- **Cliquez avec le bouton droit** sur le bureau, la barre des tâches ou un fichier pour voir ce que vous pouvez en faire.

## Langues

Ouvrez **Langues** depuis le menu Démarrer, **Paramètres → Langue & Heure → Langues et saisie**, ou **Bienvenue → Clavier → Langues**.

1. Appuyez sur **Ajouter une langue** et cherchez-la, par exemple « chinois », « pinyin » ou « 中文 ».
2. Cochez ce que vous en voulez : la saisie, les textes des menus et des fenêtres, l'orthographe, la lecture avec « Copier du texte ». Les tailles montrent ce qu'il faut télécharger. Pour cela, il vous faut Internet et votre mot de passe.
3. Appuyez sur Windows+Espace jusqu'à ce que son nom s'affiche, et écrivez. La barre des tâches montre la langue en cours.

| Pour écrire | Faites ceci |
|---|---|
| Chinois (simplifié) | Tapez en pinyin, comme `nihao`. Espace prend le premier mot, et un chiffre en prend un autre |
| Chinois (traditionnel) | Taïwan : les touches zhuyin, Cangjie ou pinyin. Hong Kong : Cangjie, Quick ou jyutping. Vous choisissez en l'ajoutant |
| Cantonais | Jyutping, comme `neihou` |
| Japonais | Tapez `nihon`, appuyez sur Espace pour choisir, puis sur Entrée |
| Coréen | Les touches sont placées comme sur un clavier coréen |
| Vietnamien | Telex : `tieengs` donne « tiếng » |

- **Pour avoir tout le bureau dans une autre langue,** appuyez sur **Utiliser pour le bureau** à côté d'elle, puis déconnectez-vous et reconnectez-vous. Les quelques applis de Vatayana lui-même (Bienvenue, Mises à jour, etc.) existent en anglais, allemand, espagnol, français et chinois simplifié. Dans les autres langues, elles restent en anglais.
- **Pour enlever une langue,** appuyez sur **Supprimer**. Ce qui est venu avec Vatayana, ou dont une autre langue a encore besoin, reste.
- Il y a de la place pour quatre dispositions de clavier à la fois. Le chinois, le japonais, le coréen et le vietnamien ne comptent pas.
- Si Firefox était ouvert, redémarrez-le pour qu'il connaisse la nouvelle orthographe. Dans les applis Windows, vous pourrez écrire après vous être déconnecté et reconnecté une fois.

## Touches pratiques

| Touches | Ce qu'elles font |
|---|---|
| Windows | Menu Démarrer |
| Alt+Tab | Changer de fenêtre |
| Windows+E | Fichiers |
| Windows+I | Paramètres |
| Windows+S, ou Windows+Q | Rechercher |
| Windows+L | Verrouiller l'écran |
| Windows+D | Afficher le bureau |
| Windows+Haut, Bas, Gauche ou Droite | Ancrer la fenêtre, l'agrandir ou la réduire |
| Windows+Ctrl+D | Nouveau bureau |
| Windows+Ctrl+Gauche, ou Droite | Bureau suivant |
| Windows+Ctrl+F4 | Fermer ce bureau. Ses fenêtres passent sur celui d'à côté |
| Windows+Origine | Réduire toutes les autres fenêtres, et les faire revenir |
| Windows+A | Paramètres rapides, derrière la petite flèche : écrans, imprimantes, clés USB et plus |
| Windows+N | Notifications |
| Windows+X | Ce que montre un clic droit sur Démarrer |
| Windows+T | Vers la barre des tâches. Continuez avec les flèches |
| Windows+Plus, ou Moins | Loupe. Windows+Échap la ferme |
| Windows+U | Accessibilité |
| Windows+Pause | À propos de cet ordinateur |
| Windows+V | Ce que vous avez copié avant |
| Impr. écran, ou Windows+Maj+S | Capture d'une partie de l'écran |
| Windows+Maj+R | Filmer une partie de l'écran ; les mêmes touches arrêtent |
| Windows+Maj+T | Copier le texte d'une image ou d'une vidéo. Les tableaux restent des tableaux, et les codes QR sont lus aussi |
| Windows+. | Émojis |
| Windows+Espace | Langue de saisie suivante |
| Windows+Ctrl+O | Clavier à l'écran |
| Ctrl+Maj+Échap | Voir ce qui tourne, et fermer ce qui est bloqué |

## Fichiers

- **Fichiers** contient vos documents, images et téléchargements. Vos propres dossiers sont sous **Dossier Personnel**.
- **Les clés USB** apparaissent à gauche quand vous les branchez. Appuyez sur le bouton d'éjection à côté du nom avant d'en retirer une. Même quand la copie est finie, la toute fin peut encore être en route.
- **Les fichiers supprimés** vont dans la Corbeille. Cliquez avec le bouton droit sur un fichier qui s'y trouve pour le remettre à sa place.
- **OneDrive :** ouvrez **OneDrive dans Fichiers** depuis le menu Démarrer et connectez-vous. Vous obtenez un dossier OneDrive que toutes les applis peuvent utiliser. La même application indique si toutes vos modifications ont été envoyées et combien d'espace est utilisé.

### Vos fichiers de Windows

- Si Windows est sur cet ordinateur, ou si vous avez branché son disque, ouvrez **Fichiers de Windows** depuis le menu Démarrer. Il copie les documents, images, musiques, vidéos, le bureau, les téléchargements et les marque-pages de la personne que vous choisissez. Le disque de Windows est seulement lu, et rien de ce que vous avez ici n'est remplacé. S'il y a déjà un autre fichier du même nom, les deux restent. Vous voyez ce que contient chaque dossier et sa taille, et vous cochez ce que vous voulez.
- Les fichiers dont OneDrive s'occupe ne peuvent pas être ouverts d'ici. Récupérez-les avec **OneDrive dans Fichiers**.
- Un disque verrouillé par BitLocker ou par le chiffrement de l'appareil ne peut pas être lu. Désactivez-le d'abord dans Windows, ou copiez-y vos fichiers sur une clé USB.
- **Les marque-pages** arrivent sous forme de fichier dans Documents. Dans Firefox, appuyez sur Ctrl+Maj+O, puis sur **Importation et sauvegarde**, et **Importer des marque-pages au format HTML**. Les mots de passe ne sont pas copiés : connectez-vous au compte de votre navigateur, ou tapez-les à nouveau.

### Les autres ordinateurs de la maison

- Le pare-feu permet de trouver les imprimantes du même réseau.
- Les ordinateurs Windows apparaissent sous **Réseau** dans Fichiers dès que vous avez dit à Vatayana que ce réseau est le vôtre. Jusque-là, tout réseau est considéré comme public, et le pare-feu les tient à l'écart et ne leur dit pas le nom de cet ordinateur. Ouvrez **Réseau**, puis **Pare-feu**, et appuyez sur **C'est chez moi**. Vous y voyez aussi ce qui est resté dehors, et pouvez le laisser entrer chez vous. Pour ouvrir un dossier partagé, appuyez sur Ctrl+L dans **Fichiers** et tapez `smb://` et l'adresse de l'autre ordinateur, comme `smb://192.168.1.20`. Dans Windows, `ipconfig` dans l'invite de commandes la montre comme adresse IPv4.

## Obtenir des applis

- **Boutique d'applications :** commencez ici et choisissez la **Boutique Flatpak** ou la **Boutique Snap**. Pour chercher, tapez d'abord un nom. Appuyez sur Installer, et la nouvelle appli apparaît d'elle-même dans le menu Démarrer. Dans **Bienvenue → Applis**, vous pouvez choisir la boutique qu'ouvre la touche Entrée, ou les deux ensemble. Pour aller directement dans l'une d'elles, faites un clic droit sur l'icône de la boutique.
- **Programmes Windows (.exe et .msi) :** double-cliquez sur le fichier. Beaucoup marchent, mais pas tous. Les jeux avec anti-triche, et les programmes qui ont besoin de leurs propres pilotes, ne marchent en général pas. S'il existe une version faite pour ce système, Vatayana la propose d'abord.
- **Fichiers pour Linux :** un site web peut en proposer plusieurs. Regardez d'abord dans la boutique : les applis qui en viennent se mettent à jour toutes seules. S'il vous faut un fichier, prenez celui qui finit par **.deb**. Double-cliquez dessus, et la boutique l'installe. Un fichier qui finit par **.AppImage** ne s'installe pas : double-cliquez dessus, et l'appli s'ouvre. N'ouvrez que des fichiers de sites auxquels vous faites confiance.
- **Supprimez une appli** dans la boutique, sous **Applis installées**. Cela marche aussi pour celles qui étaient là avec Vatayana. Les programmes Windows se suppriment dans **Bienvenue → Applis**, à côté de **Programmes Windows**.

## Word, Excel et PowerPoint

Ouvrez **Bienvenue** et choisissez **Office** pour comparer les possibilités.

- **LibreOffice** est déjà installé. Il ouvre et enregistre les fichiers Office, sans Internet.
- **Word**, **Excel**, **PowerPoint** et **Outlook**, dans le menu Démarrer, ouvrent les versions web de Microsoft. Il vous faut Internet et un compte Microsoft. Ils n'apparaissent que si vous avez coché **Windows and Office** pendant l'installation. Pour les afficher ou les masquer plus tard, ouvrez **Bienvenue → Office**.
- Cliquez sur une adresse e-mail et un nouveau message commence, dans Thunderbird s'il est installé. Pour utiliser Outlook ou Gmail, ouvrez **Liens e-mail** dans le menu Démarrer.
- Si un programme se ferme tout seul, un message le dit. Si la mémoire était pleine, fermez les onglets et les programmes dont vous n'avez pas besoin avant de le rouvrir.
- **Office sur cet ordinateur** installe l'Office de bureau complet dans un Windows caché. Il lui faut vos propres licences de Windows 11 Pro et de Microsoft 365, et un ordinateur assez puissant. Seul le compte d'un administrateur peut l'installer. Ensuite, vous pouvez aussi mettre dans le menu Démarrer d'autres programmes installés dans ce Windows, et choisir la mémoire qu'il reçoit.

## Se connecter

- **Code PIN :** ouvrez **Options de connexion**. Le code PIN sert à se connecter et à déverrouiller. Pour modifier le système, il faut toujours votre mot de passe.
- **Empreinte :** si l'ordinateur a un lecteur qui marche avec Linux, ajoutez-y aussi un doigt. Sur l'écran de verrouillage, touchez simplement le lecteur. S'il ne réagit pas, appuyez d'abord sur une touche. Sur l'écran de connexion, appuyez sur Entrée sans rien taper, puis touchez le lecteur.
- **Votre mot de passe marche toujours**, même après trop de codes PIN erronés.

### Si vous avez oublié votre mot de passe

Vous pouvez en choisir un nouveau au démarrage de l'ordinateur. Cette partie est en anglais par endroits.

1. Allumez, et appuyez plusieurs fois sur F4 (ou maintenez Maj) jusqu'à ce qu'un menu s'affiche. Choisissez la ligne qui commence par **Options avancées** (ou **Advanced options**), puis la première ligne avec **recovery mode**. Un disque chiffré demande alors son propre mot de passe.
2. Dans le menu suivant, choisissez **vatayana-password**. Acceptez l'écriture sur le disque, et choisissez votre nom.
3. Tapez deux fois le nouveau mot de passe, avec seulement des lettres sans accent et des chiffres. Laissez ensuite l'ordinateur redémarrer.

- **Vos fichiers restent comme ils sont.** Un code PIN ou un doigt marche toujours aussi. Si quelqu'un d'autre connaît peut-être le code PIN, changez-le dans **Options de connexion**.
- **Les mots de passe enregistrés par KDE ont toujours besoin de l'ancien mot de passe.** Si vous ne vous en souvenez pas, ils sont perdus. Pour qu'il ne soit plus demandé, ouvrez **Fichiers**, appuyez sur Ctrl+H, et supprimez le dossier `.local/share/kwalletd` dans votre dossier personnel. Redémarrez ensuite.
- **Toute personne qui a l'ordinateur entre les mains peut en faire autant**, ou lire le disque autrement. Seul le chiffrement du disque l'empêche : voir **Chiffrement** plus bas.

## Sur un portable

- **Fermer le capot** le met en veille, branché ou non. Si un autre écran est connecté, il reste allumé. Pour le réveiller, il faut votre code PIN, votre doigt ou votre mot de passe.
- **Quand la batterie est faible,** un message s'affiche à 10 %. À 5 %, un second compte une minute à rebours, puis le portable se met en veille. Votre travail n'est ainsi gardé que quelques heures, car la veille consomme aussi un peu. Enregistrez-le donc, et branchez vite le portable.
- **Pour toujours voir ce qui reste dans la batterie,** cliquez avec le bouton droit sur la batterie dans la barre des tâches et choisissez **Afficher le pourcentage de batterie sur l'icône lorsque non totalement chargée**.
- **Arrêter la charge à 80 %** ménage la batterie : ouvrez **Paramètres → Système de gestion de l'énergie → Configurer les paramètres avancés** et cherchez **Limite de charge**. Elle n'y est que si ce système sait le faire avec votre portable. Avec un Acer, il ne sait pas encore : l'appli d'Acer pour Windows, oui.
- **Connecté par un téléphone ?** Ouvrez **Mises à jour**, et appuyez sur **Activer** à côté de **Connecté par un téléphone, ou avec un forfait limité ?** Rien ne se télécharge alors tout seul avec cette connexion. Beaucoup de téléphones Android sont reconnus sans cela, mais pas les iPhone.

## Votre téléphone

Votre téléphone et cet ordinateur peuvent travailler ensemble avec **KDE Connect**, une appli gratuite et sans compte.

1. Installez **KDE Connect** sur le téléphone, depuis Google Play ou l'App Store d'Apple.
2. Connectez le téléphone au même Wi-Fi que cet ordinateur.
3. Ici, ouvrez **Bienvenue** et appuyez sur **Connecter** à côté de **Connectez votre téléphone**. La première fois, on vous demande si ce réseau est le vôtre, puis votre mot de passe, pour laisser les téléphones passer le pare-feu.
4. Choisissez le téléphone dans la liste et demandez-lui de s'associer. Acceptez sur le téléphone si les deux affichent le même code.

- **Avec Android :** voyez les notifications et les SMS ici et répondez-y, envoyez des fichiers dans les deux sens, partagez ce que vous copiez, utilisez le téléphone comme pavé tactile, et mettez la musique en pause quand il sonne.
- **Avec un iPhone :** envoyez des fichiers, des photos et ce que vous copiez, et utilisez-le comme pavé tactile. Cela ne marche que tant que KDE Connect est ouvert sur l'iPhone. Apple ne le laisse pas transmettre les notifications ni les messages.
- **Seulement chez vous.** Sur tout autre réseau, le pare-feu tient les téléphones à l'écart, et le Wi-Fi des cafés, des hôtels et des universités sépare en général aussi les appareils. N'acceptez jamais un téléphone que vous ne connaissez pas.
- **Si le téléphone n'apparaît pas,** vérifiez qu'il n'utilise pas les données mobiles, un VPN ou le Wi-Fi des invités. Dans **Réseau**, sous **Pare-feu**, ce réseau doit être défini comme domicile.

## Mises à jour

Vatayana se met à jour tout seul :

- **Les correctifs de sécurité** s'installent chaque jour.
- **Les applis** sont mises à jour chaque jour : celles fournies, comme Musique et Vidéos, et celles de la boutique.
- **Les parties propres à Vatayana** (le menu Démarrer, les apparences et les applis comme celle-ci) sont vérifiées chaque jour.

Elles attendent tant qu'un portable est sur batterie, ou que la connexion a un forfait limité, comme celle d'un téléphone. **Mises à jour** le dit alors. Au bout d'une semaine, elles s'installent aussi sur batterie, s'il reste au moins 40 %. Avec un forfait limité, elles attendent un mois au plus.

Les autres correctifs du système vous attendent. Une fois par semaine, un message le dit s'il y en a. Appuyez dedans sur **Ouvrir Mises à jour**, puis sur **Mettre à jour**.

Pour tout avoir tout de suite, ouvrez **Mises à jour** depuis le menu Démarrer et appuyez sur **Mettre à jour**. Si un redémarrage est demandé ensuite, enregistrez votre travail et redémarrez quand cela vous convient. L'**Historique des mises à jour**, plus bas, montre ce qui a été mis à jour et quand.

Cette version de Vatayana reçoit des correctifs de sécurité jusqu'en **avril 2029**. Elle ne propose pas d'elle-même de passer à l'Ubuntu suivant, car cela pourrait la casser.

## Protéger vos affaires

- **Points de restauration** contient des copies du *système*, auxquelles revenir si un changement se passe mal. Si le disque fait 100 Go ou plus et a beaucoup de place, Vatayana en enregistre une chaque semaine et garde les deux dernières. Si le disque se remplit, il les enlève. Créez-en une vous-même avant tout grand changement. Vos propres fichiers n'y sont pas.
- **Vos propres fichiers** ont aussi besoin d'une sauvegarde. Branchez un disque externe de 64 Go ou plus, et Vatayana demande une fois s'il faut l'utiliser. Plus tard, ouvrez **Sauvegarde** depuis le menu Démarrer. Dès lors, vos fichiers sont copiés quand ce disque est branché, une fois par jour au plus. Les anciennes versions sont gardées, et le reste du contenu du disque n'est pas touché. Les fichiers cachés, OneDrive et les données propres aux applis ne sont pas copiés.
- **Pour récupérer des fichiers,** ouvrez **Sauvegarde** avec le disque branché, et appuyez sur **Récupérer des fichiers**. Cela marche aussi sur un autre ordinateur avec Vatayana. Cherchez son nom, ou parcourez les dossiers d'un jour précédent. Choisissez une version, regardez-la, et appuyez sur **Rétablir**.
- La sauvegarde elle-même n'est pas chiffrée. Gardez le disque en lieu sûr, et pas toujours branché.
- Prenez vos applis dans la boutique. Méfiez-vous de tout le reste qui demande votre mot de passe.

### Chiffrement

Un ordinateur chiffré demande un **mot de passe du disque** à chaque démarrage. Sans lui, personne ne peut lire le disque. Il ne protège pas l'ordinateur pendant qu'il est allumé.

- **Pour l'activer,** cochez **Chiffrer cet ordinateur** pendant l'installation.
- **Déjà installé sans chiffrement ?** Sauvegardez vos fichiers, réinstallez avec la case cochée, et récupérez vos fichiers.
- **Personne ne peut vous aider si vous perdez le mot de passe du disque.** Juste après l'installation, ouvrez donc **Chiffrement** et créez une **clé de récupération** : 48 chiffres qui ouvrent aussi le disque.
- **Ne gardez pas la clé de récupération avec l'ordinateur.** Notez-la, imprimez-la ou enregistrez-la sur une clé USB. Une nouvelle remplace l'ancienne.
- **Pour changer le mot de passe du disque,** ouvrez aussi **Chiffrement**. Ce n'est pas le mot de passe avec lequel vous vous connectez.
- **Au démarrage,** le clavier est celui choisi pendant l'installation. N'utilisez que des lettres sans accent, des chiffres et des signes.
- **Si vous divisez le disque à la main,** créez d'abord une partition de 4 Go pour `/boot` : ext4, non chiffrée. Puis une partition chiffrée pour `/`. Les autres façons le font d'elles-mêmes.
- **Pour ne chiffrer que quelques fichiers,** ouvrez **Chiffrement** et créez un **dossier verrouillé**. Il s'ouvre avec son propre mot de passe.

## Quand quelque chose ne va pas

| Problème | Essayez ceci |
|---|---|
| **Internet ne marche pas** | Ouvrez **Réseau**. Il dit ce qui ne va pas et comment le réparer. Pour savoir ce qui le ralentit, ouvrez-y **Mesurer la connexion**. **Partager ce Wi-Fi** montre son mot de passe et un code pour l'appareil photo d'un téléphone. |
| **Une appli est bloquée** | Appuyez sur Ctrl+Maj+Échap, cliquez sur l'appli, puis sur **Fermer une application**. |
| **Le bureau ou la barre des tâches a disparu** | Attendez une minute. Si rien ne revient, appuyez sur Ctrl+Alt+Suppr, déconnectez-vous et reconnectez-vous. S'il manque toujours quelque chose, appuyez sur Windows+R, ouvrez **Bienvenue dans Vatayana**, choisissez **Apparence** et cliquez sur votre disposition. Cela crée une nouvelle barre des tâches. |
| **Tout est figé** | Attendez une minute. Maintenez ensuite le bouton d'alimentation pendant dix secondes, et rallumez. Ce que vous aviez enregistré est toujours là. |
| **Une appli s'est fermée toute seule** | La mémoire était peut-être pleine. Utilisez moins d'applis ou d'onglets de navigateur à la fois. |
| **Le disque est presque plein** | Ouvrez **Espace disque** pour voir ce qui prend de la place. Videz la Corbeille, et supprimez les applis que vous n'utilisez pas. |
| **Avec la clé USB, l'écran est noir ou brouillé** | Démarrez encore avec elle et choisissez **Vatayana (safe graphics)**. |
| **Le Wi-Fi d'un café ou d'un hôtel ne marche pas** | Il faut peut-être d'abord vous identifier sur une page. Appuyez sur le bouton du message qui l'annonce, ou ouvrez **Réseau** et appuyez sur **Ouvrir la page de connexion**. |
| **Pas de Wi-Fi du tout** | Branchez un câble, ou partagez l'Internet de votre téléphone par USB. Ouvrez ensuite **Pilotes** depuis le menu Démarrer, et installez ce qu'il suggère. |
| **L'ordinateur est lent** | Dans **Paramètres**, cherchez **Animations** et rendez-les plus rapides. Cherchez ensuite **Effets de bureau** et désactivez **Flou**. Avec moins de 5 Go de mémoire, les deux se font tout seuls. Ouvrez moins d'onglets à la fois dans le navigateur. Si l'ordinateur a encore un disque dur, le remplacer par un SSD est ce qui aide le plus. |
| **Une carte graphique NVIDIA est lente** | Ouvrez **Pilotes** depuis le menu Démarrer, et choisissez le pilote NVIDIA recommandé. |
| **Certaines lettres écrivent des chiffres** | Sur un petit portable, elles servent aussi de pavé numérique. Appuyez sur Verr. num., souvent avec Fn. Pour qu'il reste éteint, choisissez **Désactiver** dans **Paramètres → Clavier → Verrouillage numérique au démarrage**. |
| **Une touche spéciale du portable ne fait rien** | Essayez d'abord avec Fn. Si cela ne suffit pas, ouvrez **Paramètres → Clavier → Apprendre une touche**, appuyez sur la touche quand c'est demandé, et choisissez ce qu'elle doit faire. Si rien n'arrive de la touche, c'est dit aussi, avec ce que vous pouvez encore essayer. |
| **Pas de son** | Cliquez sur le haut-parleur dans la barre des tâches et choisissez une autre sortie. |
| **L'imprimante est introuvable** | Allumez-la et connectez-la au même Wi-Fi. Ouvrez ensuite **Paramètres**, cherchez **Imprimantes**, et appuyez sur **Ajouter une imprimante**. |
| **Une mise à jour a cassé quelque chose** | Ouvrez **Points de restauration** et revenez à un point d'avant. Si le problème vient des parties propres à Vatayana, ouvrez **Mises à jour** et appuyez sur **Revenir**. Cette version ne reviendra pas d'elle-même, mais la suivante s'installera comme d'habitude. Pour la remettre malgré tout, ouvrez encore **Mises à jour** et appuyez sur **Installer**. |
| **Il ne démarre pas, ou l'écran reste noir** | Voir plus bas. |

### S'il ne démarre plus

Essayez ceci, dans l'ordre :

1. **Redémarrez.** Maintenez le bouton d'alimentation pendant dix secondes, puis allumez. Après une coupure de courant, la vérification du disque peut prendre quelques minutes.
2. **Utilisez la version d'avant la dernière mise à jour.** Allumez, et appuyez plusieurs fois sur F4 (ou maintenez Maj) jusqu'à ce qu'un menu s'affiche. Choisissez la ligne qui commence par **Options avancées** (ou **Advanced options**), puis le deuxième numéro de version, sans « recovery mode ». Si cela marche, utilisez-la jusqu'à ce qu'une mise à jour arrange les choses.
3. **Démarrez avec un affichage simple.** Dans le même menu, choisissez une ligne avec **recovery mode**, puis **resume**. Si vous obtenez le bureau, ouvrez **Pilotes** depuis le menu Démarrer et choisissez un autre pilote graphique.
4. **Revenez à un point de restauration.** Démarrez avec la clé USB, ouvrez **Points de restauration**, choisissez le disque de cet ordinateur, puis un point. Un disque chiffré demande son mot de passe.
5. **Sauvez vos fichiers.** Le bureau de la clé USB fonctionne : vous pouvez donc les copier sur un autre disque avec **Fichiers**.

Si rien n'y fait, [décrivez le problème ici](https://github.com/Monoid13/VatayanaOS/issues). Dites ce que vous avez fait, ce qui s'est passé, et de quel ordinateur il s'agit.

## Enlever Vatayana

Copiez d'abord vos fichiers sur un autre disque.

**S'il n'y a pas de Windows à côté :** démarrez l'ordinateur avec une clé USB contenant un autre système (Media Creation Tool de Microsoft en crée une pour Windows), et laissez son programme d'installation remplacer Vatayana.

**Si vous voulez garder le Windows qui est à côté,** faites ceci dans Windows, dans cet ordre :

1. Si le disque est chiffré, enregistrez la clé de récupération en dehors de cet ordinateur.
2. Cherchez **cmd**, cliquez avec le bouton droit sur **Invite de commandes** et choisissez **Exécuter en tant qu'administrateur**. Tapez `bcdedit /set {fwbootmgr} displayorder {bootmgr} /addfirst` et appuyez sur Entrée. Cela met Windows en premier.
3. Redémarrez. **Ne continuez que si Windows démarre de lui-même, sans le menu de Vatayana.** Sur un ordinateur ancien avec BIOS, ce ne sera pas le cas : il faut d'abord remettre le code de démarrage de Windows depuis une clé USB de Windows (`bootrec /fixmbr`).
4. Ouvrez à nouveau l'invite de commandes de cette façon, et lancez ces quatre lignes. Elles enlèvent les fichiers de démarrage de Vatayana, et remettent ceux de Windows là où les ordinateurs regardent en dernier :
   - `mountvol S: /S`
   - `copy /y S:\EFI\Microsoft\Boot\bootmgfw.efi S:\EFI\Boot\bootx64.efi`
   - `rd /s /q S:\EFI\ubuntu`
   - `mountvol S: /D`
5. Ouvrez **Gestion des disques**. Cliquez avec le bouton droit sur la partition de Vatayana et choisissez **Supprimer le volume**. C'est celle qui a la taille de la place que vous aviez faite, et pas de lettre. Ne touchez pas à celles appelées **Partition système EFI** et **Partition de récupération**.
6. Cliquez avec le bouton droit sur **C:** et choisissez **Étendre le volume** pour récupérer la place.
