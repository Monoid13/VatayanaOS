# Manual de Vatayana

Cómo instalar Vatayana, usarlo cada día y resolver los problemas más comunes. En Vatayana también está en el menú Inicio: busca **Manual**.

## Instalarlo

Necesitas el archivo de Vatayana (.iso) y una memoria USB de 8 GB.

**¿Quieres conservar Windows?** Ve primero a **Windows y Vatayana juntos**.

### 1. Prepara la memoria USB

**Esto borra la memoria.** Ten a mano también tu contraseña de Windows, no solo el PIN.

1. Conéctala a cualquier equipo.
2. Abre [balenaEtcher](https://etcher.balena.io/).
3. Elige el archivo de Vatayana y luego la memoria. Empieza.

### 2. Arranca desde la memoria

1. Conéctala al equipo que quieres usar y reinicia.
2. Pulsa la tecla del menú de arranque: F12, F9, F8 o Esc.
3. Elige la memoria USB.
4. Elige **Try or Install Vatayana**.
5. Prueba el wifi y el sonido. Aún no ha cambiado nada.

### 3. Instálalo

**«Borrar el disco» lo elimina todo, también Windows. Copia antes tus archivos a otro disco.**

1. En **Bienvenida**, pulsa **Instalar**.
2. Responde a las preguntas.
3. En la página **Particiones**, elige **Borrar el disco**.
4. En un portátil, marca **Cifrar este equipo**.
5. Al final, reinicia y saca la memoria.

¿Lo has cifrado? Crea ahora una **clave de recuperación**: mira **Cifrado**, más abajo.

### Si la memoria no funciona

| Problema | Haz esto |
|---|---|
| Arranca el sistema de antes | Reinicia y pulsa la tecla antes. A veces la pantalla dice cuál es. |
| La pantalla se queda negra o se ve mal | Arranca otra vez y elige **Vatayana (safe graphics)**. |

### Instalarlo en una unidad externa

Usa un SSD de 32 GB o más, no una memoria USB.

**Desconecta antes el disco propio del equipo, si puedes. Si no, elige con cuidado.**

1. Arriba en la página **Particiones**, elige la unidad externa.
2. Elige **Borrar el disco**. Esto borra toda la unidad.
3. ¿Ves **Ubicación del gestor de arranque**? Elige ahí también la unidad externa.
4. Para usarla, conéctala y elígela en el menú de arranque.

## Windows y Vatayana juntos

Puedes tener los dos. Haz estas cuatro partes en orden.

### 1. En Windows: mira si hay cifrado

**Copia antes tus archivos importantes a otro disco.**

1. En la Configuración de Windows, busca **Cifrado de dispositivo** o **BitLocker**.
2. ¿Desactivado? Pasa a la parte 2.
3. ¿Activado? Busca tu clave de recuperación: account.microsoft.com/devices/recoverykey.
4. Guárdala fuera de este equipo.
5. Desactiva el cifrado y espera a que termine.

Casi siempre puedes volver a activarlo después. Para dejarlo activado, mira **Si Windows sigue cifrado**.

### 2. En Windows: desactiva el inicio rápido

1. Abre **Panel de control → Opciones de energía**.
2. Haz clic en **Elegir el comportamiento de los botones de inicio/apagado**.
3. Haz clic en **Cambiar la configuración actualmente no disponible**.
4. Desmarca **Activar inicio rápido** y guarda.

### 3. En Windows: haz sitio

1. Haz clic derecho en Inicio y abre **Administración de discos**.
2. Haz clic derecho en **C:** y elige **Reducir volumen**.
3. Escribe 100000, para 100 GB. Lo mínimo es 40000.
4. Redúcelo. Deja vacío el espacio nuevo.
5. Elige **Apagar**, no suspender ni hibernar.

### 4. Instala Vatayana

**Aquí nunca elijas «Borrar el disco»: eso elimina Windows.**

1. Arranca desde la memoria USB, como arriba.
2. En **Bienvenida**, pulsa **Instalar**. Si sale un aviso, léelo primero.
3. En la página **Particiones**, elige **Reemplazar una partición**.
4. En la barra **Ahora**, haz clic en el espacio vacío.
5. Lee el **Resumen**. No debe eliminar ninguna partición.
6. Al final, reinicia y saca la memoria.

### Usar los dos

- **En cada arranque,** elige uno en el menú. A los 10 segundos arranca Vatayana.
- **A Windows:** busca **Reiniciar en Windows** en el menú Inicio.
- **A Vatayana:** en Windows, simplemente reinicia.
- **Tus archivos de Windows** están en **Archivos**, en **Dispositivos**. Windows no puede abrir los de Vatayana.

### Si Windows sigue cifrado

**En el instalador, nunca elijas la parte llamada «BitLocker»: eso elimina Windows.**

- Guarda antes la clave de recuperación fuera de este equipo.
- Haz sitio en Windows, como arriba.
- Arranca Windows desde el menú de Vatayana, con **Reiniciar en Windows** o desde el menú de arranque del equipo.
- ¿Pide la clave de recuperación cada vez desde el menú de Vatayana? Usa una de las otras formas.

### Si arranca Windows sin preguntar

Puede pasar tras una actualización grande de Windows.

1. Abre el menú de arranque: F12, F9, F8 o Esc.
2. Elige **ubuntu**: es Vatayana. ¿No está? Elige el nombre del disco.
3. En Vatayana, abre **Bienvenida** y elige **Aplicaciones**.
4. Pulsa **Recuperarlo**.

### Si algo va mal

| Problema | Haz esto |
|---|---|
| Los archivos de Windows se abren, pero no se pueden cambiar | Desactiva el inicio rápido, como arriba. |
| Windows pide una clave de recuperación de BitLocker | Escribe la que guardaste. |
| Windows dice que tu PIN no está disponible | Inicia sesión con la contraseña. Después configura el PIN otra vez: **Configuración → Cuentas → Opciones de inicio de sesión**. Nunca borres el TPM por eso: también elimina otras claves. |
| El reloj va mal en primavera u otoño | Conéctate a internet un minuto. |
| El reloj va mal y Windows usa la hora universal (UTC) | En Vatayana, abre **Terminal** y ejecuta `sudo timedatectl set-local-rtc 0`. |
| No aparece **Reiniciar en Windows** | Reinicia y elige Windows en el menú. |
| **Recuperarlo** no ayuda | Pon **ubuntu** en primer lugar en los ajustes del firmware del equipo. |
| Un Acer no tiene menú de arranque | Pulsa F2 mientras arranca. En **Main**, activa **F12 Boot Menu**. |
| Un Acer olvida **ubuntu** | Pulsa F2 y pon una contraseña de supervisor. Luego elige `EFI/ubuntu/shimx64.efi` en **Security → Select an UEFI file as trusted**. |
| El instalador no muestra el disco | Puede que Intel RST (RAID, Optane) lo oculte. No lo cambies sin más a AHCI: puede que Windows ya no arranque. Guarda la clave de recuperación y lee [lo que dice Ubuntu sobre RST](https://documentation.ubuntu.com/desktop/en/latest/reference/intel-rst-during-ubuntu-installation/) (en inglés). |
| Los ajustes del firmware dicen **VMD** | Déjalo activado. Vatayana puede usar esos discos. |

## ¿Dónde está?

Lo que conoces de Windows y dónde encontrarlo aquí. **Bienvenida → ¿Dónde está?** tiene una lista más larga con botones y un buscador.

| En Windows | Aquí |
|---|---|
| Panel de control | **Configuración** (Windows+I) |
| Administrador de tareas | **Administrador de tareas** (Ctrl+Mayús+Esc, o clic derecho en Inicio) |
| Explorador de archivos, Este equipo | **Archivos** (Windows+E) |
| C: y D: | No hay letras de unidad. Los demás discos y memorias USB están a la izquierda en **Archivos** |
| Papelera de reciclaje | En el escritorio, y a la izquierda en **Archivos** |
| Agregar o quitar programas | **Tienda de aplicaciones**, en **Aplicaciones instaladas** |
| Windows Update | **Actualizaciones** |
| Seguridad de Windows | **Bienvenida → Seguridad** |
| Administrador de dispositivos | **Controladores**. Lo que hay dentro del equipo está en **Información del sistema** |
| Administración de discos | **Discos** |
| Liberador de espacio en disco | **Espacio en disco** |
| Restaurar sistema | **Puntos de restauración** |
| Bloc de notas | **Editor de texto** |
| Paint | **Paint** |
| Impr Pant | La misma tecla |
| Ctrl+Alt+Supr | Las mismas teclas: ahí puedes reiniciar, apagar o cerrar la sesión |
| Símbolo del sistema, PowerShell | **Terminal**, con otras órdenes que en Windows |

## ¿Cómo se hace?

| Para | Haz esto |
|---|---|
| Firmar un PDF | Haz doble clic en él y se abrirá en Firefox. Pulsa **Añadir firma** arriba, dibuja o escribe tu nombre, colócalo en su sitio y guarda el archivo |
| Escanear una página | Enciende el escáner, abre **Escáner**, pulsa **Escanear** y guárdala como PDF o como imagen |
| Usar un proyector o una segunda pantalla | Conéctalo, pulsa Windows+P y elige |
| Conectar auriculares Bluetooth | Mantén pulsado el botón de los auriculares hasta que parpadee su luz. Luego haz clic en el símbolo de Bluetooth de la barra de tareas y añádelos como dispositivo nuevo |
| Cambiar la zona horaria | Haz clic derecho en el reloj de la barra de tareas, abre los ajustes de fecha y hora y elige la zona horaria |
| Prestar el portátil a alguien | Abre **Configuración → Usuarios** y añade un usuario de tipo **Estándar**. Luego cierra la sesión. Tendrá su propio escritorio, y no podrá abrir tus archivos ni cambiar el sistema |
| Crear un escritorio nuevo | Pulsa Windows+Tab y haz clic en el signo más de arriba. Con Windows+Ctrl+Izquierda y Derecha pasas de uno a otro |

## El escritorio

- **Menú Inicio:** pulsa la tecla Windows. Muestra tus aplicaciones ancladas y, justo debajo, todas las demás de la A a la Z. **Todas las aplicaciones** muestra solo la lista completa. Escribe para buscar aplicaciones, ajustes y archivos. Los últimos archivos que has abierto están en **Archivos recientes**.
- **Anclar una aplicación:** haz clic derecho sobre ella en el menú Inicio.
- **Clic derecho en Inicio** para el Administrador de tareas, Configuración, Archivos y algunas más.
- **Poner ventanas una al lado de otra:** arrastra una al borde de la pantalla, o pulsa Windows+Izquierda o Windows+Derecha. En el lado libre aparecen tus otras ventanas: haz clic en una para ponerla ahí.
- **Tres dedos en el panel táctil:** deslízalos hacia arriba para ver todas las ventanas, y hacia abajo para volver o mostrar el escritorio.
- **Más de un escritorio:** pulsa el botón junto a Inicio, o Windows+Tab, y luego **+** arriba. Con tres dedos a la izquierda o a la derecha pasas de un escritorio a otro, y siguen ahí después de reiniciar.
- **Capturar la pantalla:** pulsa Impr Pant y dibuja un recuadro. La imagen queda lista para pegar y también se guarda en **Imágenes → Capturas de pantalla**. La misma aplicación, **Recortes**, graba la pantalla en vídeo. Las grabaciones se guardan en **Vídeos → Videocapturas de pantalla** como WebM. Si un programa como PowerPoint necesita MP4, elígelo en la configuración de Recortes, en **Guardar vídeo**.
- **Escribir una nota rápida:** abre **Editor de texto**.
- **Tomar notas con matemáticas:** abre **Notas**. Cada nota es una hoja, y la barra de arriba tiene todos los signos y todas las partes de una fórmula: un clic los pone donde está el cursor. Con Ctrl+F se busca uno por su nombre. **Tab** pasa al siguiente hueco de una fórmula, **Intro** termina la celda y **Mayús+Intro** empieza una línea nueva, o una fila nueva en una matriz. En una derivada mixta o en integrales iteradas, añade una variable. Una celda con `=A1+B1` calcula el resultado; con un espacio, como en `= 5`, se queda como está. **Ctrl+D** copia la primera celda elegida en las de abajo, **Ctrl+R** en las de al lado, y lo que suman los números elegidos aparece debajo de la hoja. Arrastra el borde de una columna, de una fila o de una imagen elegida para cambiar su tamaño. Las notas se guardan solas en **Documentos → Notes**, y **Exportar** crea un archivo de Excel o una imagen. En el archivo de Excel, las fórmulas son imágenes.
- **Calcular:** abre **Calculadora**, o pulsa la tecla de calculadora del teclado. El botón de arriba a la izquierda lleva a los cálculos científicos, las gráficas, los números para programar, las fechas, las unidades y las monedas. En **Estándar**, cada paso se calcula al momento, como en Windows: 2 + 3 × 4 da 20. En **Científica**, la multiplicación va antes que la suma y da 14. **Gráficas** dibuja curvas, ecuaciones, áreas y puntos, con controles deslizantes para letras como a y tablas con una curva por sus puntos. **Gráficas en 3D** dibuja curvas en el espacio y superficies: arrastra para girarlas y elige **Detalles** para saber más sobre la línea elegida. **Álgebra** resuelve ecuaciones y trabaja con derivadas, integrales, matrices, estadística, conjuntos y más, sin internet: señala un símbolo para ver un ejemplo y elige **Mostrar los pasos** para ver cómo se llega a una respuesta. Con `a := 5` o `f(x) := x² + 1` guarda un valor o una función, y la flecha arriba recupera las preguntas anteriores. También puedes preguntar con palabras, como «área entre x² y x + 2», o pegar LaTeX. **Álgebra** también conoce unidades y constantes, como `60 mph in km/h`, sucesiones, pruebas estadísticas, triángulos y otras figuras, ecuaciones químicas, préstamos y fechas: las teclas de **Más** muestran cómo. Los tipos de cambio vienen del Banco Central Europeo, y solo cuando abres **Moneda**.
- **Escribir sin teclado:** abre **Teclado en pantalla**. Funciona con ratón o con pantalla táctil, y también hay un botón para él en las pantallas de inicio de sesión y de bloqueo.
- **Escribir en chino, japonés u otro idioma:** mira **Idiomas**, más abajo.
- **Cambiar el aspecto:** abre **Bienvenida** y elige **Aspecto**. Hay tres diseños, claro y oscuro, y ocho colores. Si tienes dos pantallas o más, ahí está también **Barra de tareas en todas las pantallas**.
- **Quitar o poner el agua en movimiento, las animaciones y los menús translúcidos:** abre **Configuración → Aspecto y estilo → Efectos gráficos**. Con la batería, el agua está quieta, a no ser que elijas otra cosa allí.
- **Haz clic derecho** en el escritorio, la barra de tareas o un archivo para ver qué puedes hacer con él.

## Idiomas

Abre **Idiomas** desde el menú Inicio, desde **Configuración → Idioma y hora → Idiomas y escritura** o desde **Bienvenida → Teclado → Idiomas**.

1. Pulsa **Añadir un idioma** y búscalo, por ejemplo «chino», «pinyin» o «中文».
2. Marca lo que quieras de él: escribir, los textos de menús y ventanas, la ortografía, leerlo con «Copiar texto». Los tamaños muestran lo que hay que descargar. Para eso necesitas internet y tu contraseña.
3. Pulsa Windows+Espacio hasta que aparezca su nombre y escribe. La barra de tareas muestra en qué idioma estás.

| Para escribir | Haz esto |
|---|---|
| Chino (simplificado) | Escribe en pinyin, como `nihao`. Espacio toma la primera palabra, y un número toma otra |
| Chino (tradicional) | Taiwán: las teclas zhuyin, Cangjie o pinyin. Hong Kong: Cangjie, Quick o jyutping. Lo eliges al añadirlo |
| Cantonés | Jyutping, como `neihou` |
| Japonés | Escribe `nihon`, pulsa Espacio para elegir, y Entrar |
| Coreano | Las teclas están colocadas como en un teclado coreano |
| Vietnamita | Telex: `tieengs` da «tiếng» |

- **Para tener todo el escritorio en otro idioma,** pulsa **Usar en el escritorio** a su lado, cierra la sesión y vuelve a entrar. Las pocas aplicaciones propias de Vatayana (Bienvenida, Actualizaciones y demás) están en inglés, alemán, español, francés y chino simplificado. En otros idiomas se quedan en inglés.
- **Para quitar un idioma,** pulsa **Quitar**. Lo que venía con Vatayana, o lo que todavía necesita otro idioma, se queda.
- Caben cuatro distribuciones de teclado a la vez. El chino, el japonés, el coreano y el vietnamita no cuentan.
- Si Firefox estaba abierto, reinícialo para que use la ortografía nueva. En las aplicaciones de Windows podrás escribir después de cerrar la sesión y volver a entrar una vez.

## Teclas útiles

| Teclas | Qué hacen |
|---|---|
| Windows | Menú Inicio |
| Alt+Tab | Cambiar de ventana |
| Windows+E | Archivos |
| Windows+I | Configuración |
| Windows+S, o Windows+Q | Buscar |
| Windows+L | Bloquear la pantalla |
| Windows+D | Mostrar el escritorio |
| Windows+Arriba, Abajo, Izquierda o Derecha | Acoplar la ventana, agrandarla o guardarla |
| Windows+Ctrl+D | Escritorio nuevo |
| Windows+Ctrl+Izquierda, o Derecha | Escritorio siguiente |
| Windows+Ctrl+F4 | Cerrar este escritorio. Sus ventanas pasan al de al lado |
| Windows+Inicio | Minimizar todas las demás ventanas, y recuperarlas |
| Windows+A | Configuración rápida, tras la flecha pequeña: pantallas, impresoras, unidades USB y más |
| Windows+N | Notificaciones |
| Windows+X | Lo que muestra un clic derecho en Inicio |
| Windows+T | A la barra de tareas. Sigue con las flechas |
| Windows+Más, o Menos | Lupa. Windows+Esc la cierra |
| Windows+U | Accesibilidad |
| Windows+Pausa | Acerca de este equipo |
| Windows+V | Lo que copiaste antes |
| Impr Pant, o Windows+Mayús+S | Captura de una parte de la pantalla |
| Windows+Mayús+R | Grabar una parte de la pantalla; las mismas teclas paran la grabación |
| Windows+Mayús+T | Copiar texto de una imagen o un vídeo. Las tablas siguen siendo tablas, y también lee códigos QR |
| Windows+. | Emojis |
| Windows+Espacio | Siguiente idioma para escribir |
| Windows+Ctrl+O | Teclado en pantalla |
| Ctrl+Mayús+Esc | Ver qué está en marcha y cerrar lo que se ha quedado colgado |

## Archivos

- En **Archivos** están tus documentos, imágenes y descargas. Tus propias carpetas están en **Carpeta personal**.
- **Las memorias USB** aparecen a la izquierda al conectarlas. Pulsa el botón de expulsar junto al nombre antes de sacar una. Aunque la copia haya terminado, puede que falte por llegar un último trozo.
- **Los archivos eliminados** van a la papelera de reciclaje. Haz clic derecho en un archivo de ahí para devolverlo a su sitio.
- **OneDrive:** abre **OneDrive en Archivos** desde el menú Inicio e inicia sesión. Tendrás una carpeta de OneDrive que cualquier aplicación puede usar. La misma aplicación dice si todos tus cambios se han enviado y cuánto espacio se usa.

### Tus archivos de Windows

- Si Windows está en este equipo, o has conectado su disco, abre **Archivos de Windows** desde el menú Inicio. Copia los documentos, imágenes, música, vídeos, escritorio, descargas y marcadores de la persona que elijas. La unidad de Windows solo se lee, y no se sustituye nada de lo que tienes aquí. Si ya hay otro archivo con el mismo nombre, se quedan los dos. Ves qué hay en cada carpeta y cuánto ocupa, y marcas lo que quieres.
- Los archivos de los que se ocupa OneDrive no se pueden abrir desde aquí. Consíguelos con **OneDrive en Archivos**.
- Una unidad bloqueada con BitLocker o con el cifrado de dispositivo no se puede leer. Desactívalo antes en Windows, o copia allí tus archivos a una unidad USB.
- **Los marcadores** llegan como un archivo en Documentos. En Firefox, pulsa Ctrl+Mayús+O, después **Importar y respaldar** e **Importar marcadores**. Las contraseñas no se copian: inicia sesión en la cuenta de tu navegador o escríbelas de nuevo.

### Otros equipos de tu casa

- El cortafuegos permite encontrar las impresoras de la misma red.
- Los equipos con Windows aparecen en **Red** dentro de Archivos en cuanto le dices a Vatayana que esta es tu propia red. Hasta entonces, toda red cuenta como pública y el cortafuegos los deja fuera y no les dice el nombre de este equipo. Abre **Red**, luego **Cortafuegos**, y pulsa **Es mi casa**. Ahí también ves qué se quedó fuera, y puedes dejarlo entrar en casa. Para abrir una carpeta compartida, pulsa Ctrl+L en **Archivos** y escribe `smb://` y la dirección del otro equipo, como `smb://192.168.1.20`. En Windows, `ipconfig` en el Símbolo del sistema la muestra como dirección IPv4.

## Conseguir aplicaciones

- **Tienda de aplicaciones:** empieza por aquí y elige la **Tienda Flatpak** o la **Tienda Snap**. Para buscar, escribe antes un nombre. Pulsa Instalar y la aplicación nueva aparece sola en el menú Inicio. En **Bienvenida → Aplicaciones** puedes elegir qué tienda abre Intro, o las dos juntas. Para ir directamente a una, haz clic derecho en el icono de la tienda.
- **Programas de Windows (.exe y .msi):** haz doble clic en el archivo. Muchos funcionan, pero no todos. Los juegos con antitrampas y los programas que necesitan sus propios controladores no suelen funcionar. Si hay una versión hecha para este sistema, Vatayana te la ofrece primero.
- **Archivos para Linux:** una página web puede ofrecer varios. Mira antes en la tienda: las aplicaciones de ahí se actualizan solas. Si necesitas un archivo, coge el que termina en **.deb**. Haz doble clic en él y la tienda lo instala. Un archivo que termina en **.AppImage** no se instala: haz doble clic en él y la aplicación se abre. Abre solo archivos de páginas web en las que confíes.
- **Quita una aplicación** en la tienda, en **Aplicaciones instaladas**. También sirve para las que venían con Vatayana. Los programas de Windows se quitan en **Bienvenida → Aplicaciones**, junto a **Programas de Windows**.

## Word, Excel y PowerPoint

Abre **Bienvenida** y elige **Office** para comparar las opciones.

- **LibreOffice** ya está instalado. Abre y guarda archivos de Office, sin internet.
- **Word**, **Excel**, **PowerPoint** y **Outlook**, en el menú Inicio, abren las versiones web de Microsoft. Necesitas internet y una cuenta de Microsoft. Solo aparecen si marcaste **Windows and Office** al instalar. Para mostrarlos u ocultarlos después, abre **Bienvenida → Office**.
- Haz clic en una dirección de correo y empieza un mensaje nuevo, en Thunderbird si está instalado. Para usar Outlook o Gmail, abre **Enlaces de correo** en el menú Inicio.
- Si un programa se cierra solo, un mensaje lo dice. Si la memoria estaba llena, cierra las pestañas y los programas que no necesites antes de volver a abrirlo.
- **Office en este equipo** prepara el Office de escritorio completo dentro de un Windows oculto. Necesita tus propias licencias de Windows 11 Pro y Microsoft 365, y un equipo bastante potente. Solo puede prepararlo la cuenta de un administrador. Después también puedes poner en el menú Inicio otros programas que hayas instalado en ese Windows, y elegir cuánta memoria recibe.

## Iniciar sesión

- **PIN:** abre **Opciones de inicio de sesión**. El PIN sirve para iniciar sesión y para desbloquear. Para cambiar el sistema sigue haciendo falta tu contraseña.
- **Huella:** si el equipo tiene un lector que funciona con Linux, añade ahí también un dedo. En la pantalla de bloqueo, basta con tocar el lector. Si no reacciona, pulsa antes una tecla. En la pantalla de inicio de sesión, pulsa Entrar sin escribir nada y después toca el lector.
- **Tu contraseña siempre funciona**, también después de demasiados PIN equivocados.

### Si has olvidado tu contraseña

Puedes poner una nueva mientras arranca el equipo. Esta parte está en inglés en algunos sitios.

1. Enciende y pulsa F4 varias veces (o mantén pulsada Mayús) hasta que aparezca un menú. Elige la línea que empieza por **Opciones avanzadas** (o **Advanced options**), y después la primera línea con **recovery mode**. Un disco cifrado pide entonces su propia contraseña.
2. En el menú siguiente, elige **vatayana-password**. Acepta que se escriba en el disco y elige tu nombre.
3. Escribe la nueva contraseña dos veces, solo con letras sin acentos y cifras. Después deja que el equipo se reinicie.

- **Tus archivos quedan como están.** Un PIN o un dedo también siguen funcionando. Si otra persona puede saber el PIN, cámbialo en **Opciones de inicio de sesión**.
- **Las contraseñas que guardó KDE siguen necesitando la contraseña antigua.** Si no la recuerdas, se han perdido. Para que deje de pedirla, abre **Archivos**, pulsa Ctrl+H y borra la carpeta `.local/share/kwalletd` de tu carpeta personal. Después reinicia.
- **Cualquiera que tenga el equipo en las manos puede hacer lo mismo**, o leer el disco de otras formas. Solo lo impide cifrar el disco: mira **Cifrado** más abajo.

## En un portátil

- **Al cerrar la tapa** se suspende, esté enchufado o no. Si hay otra pantalla conectada, sigue encendido. Para reanudarlo necesitas tu PIN, tu dedo o tu contraseña.
- **Cuando queda poca batería,** aparece un aviso al 10 %. Al 5 %, un segundo aviso cuenta un minuto hacia atrás, y después el portátil se suspende. Así tu trabajo solo se conserva unas horas, porque suspendido también gasta un poco. Guárdalo y enchúfalo pronto.
- **Para ver siempre cuánta batería queda,** haz clic derecho en la batería de la barra de tareas y elige **Mostrar el porcentaje de la batería en el icono cuando no está completamente cargada**.
- **Dejar de cargar al 80 %** cuida más la batería: abre **Configuración → Gestión de energía → Configurar preferencias avanzadas** y busca **Límite de carga**. Solo aparece si este sistema puede hacerlo con tu portátil. Con un Acer todavía no puede: la aplicación de Acer para Windows sí.
- **¿Conectado a través de un móvil?** Abre **Actualizaciones** y pulsa **Activar** junto a **¿Conectado a través de un móvil o con un límite de datos?** Así no se descarga nada por sí solo con esa conexión. Muchos móviles Android se reconocen sin hacerlo, pero los iPhone no.

## Tu teléfono

Tu teléfono y este equipo pueden trabajar juntos con **KDE Connect**, una aplicación gratuita y sin cuenta.

1. Instala **KDE Connect** en el teléfono, desde Google Play o la App Store de Apple.
2. Conecta el teléfono al mismo wifi que este equipo.
3. Aquí, abre **Bienvenida** y pulsa **Conectar** junto a **Conecta tu teléfono**. La primera vez te pregunta si esta es tu propia red, y te pide la contraseña, para dejar pasar los teléfonos por el cortafuegos.
4. Elige el teléfono en la lista y pídele que se vincule. Acepta en el teléfono si los dos muestran el mismo código.

- **Con Android:** ve y responde aquí notificaciones y mensajes de texto, envía archivos en los dos sentidos, comparte lo que copias, usa el teléfono como panel táctil y pausa la música cuando suene.
- **Con un iPhone:** envía archivos, fotos y lo que copias, y úsalo como panel táctil. Solo funciona mientras KDE Connect está abierto en el iPhone. Apple no le deja pasar notificaciones ni mensajes.
- **Solo en casa.** En cualquier otra red, el cortafuegos deja fuera los teléfonos, y el wifi de cafeterías, hoteles y universidades suele mantener separados los dispositivos. No aceptes nunca un teléfono que no conozcas.
- **Si no aparece el teléfono,** comprueba que no esté usando datos móviles, una VPN o el wifi de invitados. En **Red**, dentro de **Cortafuegos**, esta red debe estar configurada como casa.

## Actualizaciones

Vatayana se actualiza solo:

- **Las correcciones de seguridad** se instalan cada día.
- **Las aplicaciones** se actualizan cada día: las incluidas, como Música y Vídeos, y las de la tienda.
- **Las partes propias de Vatayana** (el menú Inicio, los aspectos y aplicaciones como esta) se comprueban cada día.

Esperan mientras un portátil funciona con la batería, o mientras la conexión tiene un límite de datos, como la de un móvil. **Actualizaciones** lo dice entonces. Al cabo de una semana se instalan también con la batería, si le queda al menos un 40 %. Con un límite de datos, esperan un mes como máximo.

Las demás correcciones del sistema te esperan. Una vez por semana, un mensaje lo dice si hay alguna. Pulsa en él **Abrir Actualizaciones** y luego **Actualizar ahora**.

Para tenerlo todo ya, abre **Actualizaciones** desde el menú Inicio y pulsa **Actualizar ahora**. Si después te pide reiniciar, guarda tu trabajo y reinicia cuando te venga bien. El **Historial de actualizaciones**, más abajo, muestra qué se actualizó y cuándo.

Esta versión de Vatayana recibe correcciones de seguridad hasta **abril de 2029**. No ofrece por sí sola pasar al siguiente Ubuntu, porque eso podría estropearla.

## Proteger tus cosas

- **Puntos de restauración** guarda copias del *sistema*, para volver a ellas si un cambio sale mal. Si el disco tiene 100 GB o más y bastante sitio, Vatayana guarda una cada semana y conserva las dos últimas. Si el disco se llena, las quita. Crea una tú mismo antes de cualquier cambio grande. No incluyen tus propios archivos.
- **Tus propios archivos** también necesitan una copia de seguridad. Conecta una unidad externa de 64 GB o más, y Vatayana te pregunta una vez si quieres usarla para eso. Más adelante, abre **Copia de seguridad** desde el menú Inicio. Desde entonces, tus archivos se copian cada vez que esa unidad está conectada, como mucho una vez al día. Se conservan las versiones anteriores, y lo demás que haya en la unidad se queda. No se copian los archivos ocultos, OneDrive ni los datos propios de las aplicaciones.
- **Para recuperar archivos,** abre **Copia de seguridad** con la unidad conectada y pulsa **Recuperar archivos**. También funciona en otro equipo con Vatayana. Busca su nombre o recorre las carpetas de un día anterior. Elige una versión, mírala y pulsa **Recuperarlo**.
- La copia de seguridad en sí no está cifrada. Guarda la unidad en un lugar seguro, y no la dejes siempre conectada.
- Consigue las aplicaciones en la tienda. Ten cuidado con cualquier otra cosa que te pida la contraseña.

### Cifrado

Un equipo cifrado pide una **contraseña del disco** en cada arranque. Sin ella, nadie puede leer el disco. No protege el equipo mientras está encendido.

- **Para activarlo,** marca **Cifrar este equipo** al instalar.
- **¿Ya lo instalaste sin cifrar?** Haz una copia de tus archivos, instala de nuevo con la casilla marcada y recupera tus archivos.
- **Nadie puede ayudarte si pierdes la contraseña del disco.** Por eso, justo después de instalar, abre **Cifrado** y crea una **clave de recuperación**: 48 cifras que también abren el disco.
- **No guardes la clave de recuperación junto al equipo.** Apúntala, imprímela o guárdala en una unidad USB. Una nueva sustituye a la anterior.
- **Para cambiar la contraseña del disco,** abre también **Cifrado**. No es la contraseña con la que inicias sesión.
- **Al arrancar,** el teclado es el que elegiste al instalar. Usa solo letras sin acentos, cifras y signos.
- **Si divides el disco a mano,** crea primero una partición de 4 GB para `/boot`: ext4, sin cifrar. Luego una cifrada para `/`. Las otras formas lo hacen solas.
- **Para cifrar solo algunos archivos,** abre **Cifrado** y crea una **carpeta protegida**. Se abre con una contraseña propia.

## Cuando algo va mal

| Problema | Prueba esto |
|---|---|
| **Internet no funciona** | Abre **Red**. Te dice qué va mal y cómo arreglarlo. Para saber qué lo hace lento, abre allí **Medir la conexión**. **Compartir este wifi** muestra la contraseña y un código para la cámara del móvil. |
| **Una aplicación no responde** | Pulsa Ctrl+Mayús+Esc, haz clic en la aplicación y después en **Salir de la aplicación**. |
| **Han desaparecido el escritorio o la barra de tareas** | Espera un minuto. Si no vuelven, pulsa Ctrl+Alt+Supr, cierra la sesión y vuelve a entrar. Si siguen sin aparecer, pulsa Windows+R, abre **Te damos la bienvenida a Vatayana**, elige **Aspecto** y haz clic en tu diseño. Eso crea una barra de tareas nueva. |
| **Todo está congelado** | Espera un minuto. Después mantén pulsado el botón de encendido diez segundos y enciende de nuevo. Lo que habías guardado sigue ahí. |
| **Una aplicación se cerró sola** | Puede que la memoria estuviera llena. Usa menos aplicaciones o pestañas del navegador a la vez. |
| **El disco está casi lleno** | Abre **Espacio en disco** para ver qué ocupa el sitio. Vacía la papelera de reciclaje y quita las aplicaciones que no uses. |
| **Con la memoria USB, la pantalla se queda negra o se ve mal** | Arranca otra vez desde ella y elige **Vatayana (safe graphics)**. |
| **El wifi de una cafetería o un hotel no funciona** | Puede que antes tengas que iniciar sesión en una página. Pulsa el botón del mensaje que lo avisa, o abre **Red** y pulsa **Abrir la página de inicio de sesión**. |
| **No hay wifi** | Conecta un cable, o comparte el internet del móvil por USB. Después abre **Controladores** desde el menú Inicio e instala lo que te sugiera. |
| **El equipo va lento** | En **Configuración**, busca **Animaciones** y ponlas más rápidas. Después busca **Efectos del escritorio** y desactiva **Desenfocar**. Con menos de 5 GB de memoria, las dos cosas se hacen solas. Usa menos pestañas del navegador a la vez. Si el equipo todavía tiene un disco duro, lo que más ayuda es cambiarlo por un SSD. |
| **Una tarjeta gráfica NVIDIA va lenta** | Abre **Controladores** desde el menú Inicio y elige el controlador de NVIDIA recomendado. |
| **Algunas letras escriben números** | En los portátiles pequeños también hacen de teclado numérico. Pulsa Bloq Num, a menudo junto con Fn. Para que siga apagado, elige **Desactivar** en **Configuración → Teclado → Bloqueo numérico al iniciar**. |
| **Una tecla especial del portátil no hace nada** | Prueba primero junto con Fn. Si no sirve, abre **Configuración → Teclado → Enseñar una tecla**, pulsa la tecla cuando te lo pida y elige qué debe hacer. Si no llega nada de la tecla, también te lo dice, y qué más puedes probar. |
| **No hay sonido** | Haz clic en el altavoz de la barra de tareas y elige otra salida. |
| **No se encuentra la impresora** | Enciéndela y conéctala al mismo wifi. Después abre **Configuración**, busca **Impresoras** y pulsa **Añadir impresora**. |
| **Una actualización estropeó algo** | Abre **Puntos de restauración** y vuelve a uno anterior. Si el problema son las partes propias de Vatayana, abre **Actualizaciones** y pulsa **Volver**. Esa versión no volverá por sí sola, pero la siguiente se instalará como siempre. Para recuperarla de todos modos, abre otra vez **Actualizaciones** y pulsa **Instalar**. |
| **No arranca, o la pantalla se queda negra** | Mira más abajo. |

### Si ya no arranca

Prueba esto, en este orden:

1. **Enciende otra vez.** Mantén pulsado el botón de encendido diez segundos y después enciende. Tras un corte de luz, comprobar el disco puede tardar algunos minutos.
2. **Usa la versión anterior a la última actualización.** Enciende y pulsa F4 varias veces (o mantén pulsada Mayús) hasta que aparezca un menú. Elige la línea que empieza por **Opciones avanzadas** (o **Advanced options**), y después el segundo número de versión, sin «recovery mode». Si funciona, úsala hasta que una actualización lo arregle.
3. **Arranca con gráficos sencillos.** En el mismo menú, elige una línea con **recovery mode** y después **resume**. Si llegas al escritorio, abre **Controladores** desde el menú Inicio y elige otro controlador gráfico.
4. **Vuelve a un punto de restauración.** Arranca desde la memoria USB, abre **Puntos de restauración**, elige el disco de este equipo y después un punto. Un disco cifrado pide su contraseña.
5. **Salva tus archivos.** El escritorio de la memoria USB funciona, así que puedes copiarlos a otro disco con **Archivos**.

Si nada de esto ayuda, [describe el problema aquí](https://github.com/Monoid13/VatayanaOS/issues). Cuenta qué hiciste, qué pasó y qué equipo es.

## Quitar Vatayana

Copia antes tus archivos a otro disco.

**Si no hay un Windows al lado:** arranca el equipo desde una memoria USB con otro sistema (Media Creation Tool, de Microsoft, crea una para Windows) y deja que su instalador sustituya a Vatayana.

**Si quieres conservar el Windows que hay al lado,** haz esto en Windows, en este orden:

1. Si la unidad está cifrada, guarda la clave de recuperación fuera de este equipo.
2. Busca **cmd**, haz clic derecho en **Símbolo del sistema** y elige **Ejecutar como administrador**. Escribe `bcdedit /set {fwbootmgr} displayorder {bootmgr} /addfirst` y pulsa Entrar. Esto pone Windows en primer lugar.
3. Reinicia. **Sigue solo si Windows arranca por sí solo, sin el menú de Vatayana.** En un equipo antiguo con BIOS no lo hará: antes hay que restaurar el código de arranque de Windows desde una memoria USB de Windows (`bootrec /fixmbr`).
4. Abre otra vez así el Símbolo del sistema y ejecuta estas cuatro líneas. Quitan los archivos de arranque de Vatayana y vuelven a poner los de Windows en el lugar donde los equipos miran al final:
   - `mountvol S: /S`
   - `copy /y S:\EFI\Microsoft\Boot\bootmgfw.efi S:\EFI\Boot\bootx64.efi`
   - `rd /s /q S:\EFI\ubuntu`
   - `mountvol S: /D`
5. Abre **Administración de discos**. Haz clic derecho en la partición de Vatayana y elige **Eliminar volumen**. Es la que ocupa el sitio que hiciste y no tiene letra. No toques las que se llaman **Partición de sistema EFI** y **Partición de recuperación**.
6. Haz clic derecho en **C:** y elige **Extender volumen** para recuperar el espacio.
