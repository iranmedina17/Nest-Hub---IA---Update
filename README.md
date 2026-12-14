# Arte y hora para Google Nest Hub

Arte de fondo, un reloj grande y una galería que se renueva. Una pantalla web personal que se muestra en el Nest Hub mediante Google Cast.

**Versión 0.1.0 · Proyecto independiente, sin afiliación con Google, Microsoft, NASA o ESA.**

## Qué hace

- Muestra un reloj ajustable entre 72 y 190 px, con fecha y formato de 12 o 24 horas.
- Combina paisajes diarios de Bing, vistas de la Tierra de NASA e imágenes de ESA/Hubble.
- Consulta también NASA APOD; incorpora únicamente imágenes compatibles sin copyright ajeno indicado.
- Busca novedades cada 12 horas y permite pedirlas con **Buscar novedades**.
- Guarda imágenes en el equipo y mezcla la colección sin repetir hasta terminar cada tanda.
- Permite tocar el fondo para pasar a otra imagen y elegir fotos desde el panel de controles.
- Recupera la pantalla cuando el receptor vuelve al modo de fondo, si esta opción está activada.
- Conserva el tamaño del reloj, el contraste y los demás ajustes entre sesiones.

No modifica el firmware ni el Marco de fotos de Google. Funciona como una sesión Cast y necesita un equipo anfitrión encendido en la misma red. No requiere Home Assistant, una cuenta de desarrollador ni claves de API.

## Instalación rápida en Windows

Necesitas **Python 3.12 o superior**, acceso a Internet durante la instalación y un Nest Hub accesible desde el equipo. Windows 10/11 incluye `curl`, utilizado para consultar las fuentes con los certificados del sistema.

1. Descarga o clona este repositorio y extrae la carpeta completa.
2. Abre **`instalar.cmd`** para crear el entorno e instalar las dependencias.
3. Abre **`iniciar.cmd`**. En el primer inicio, escribe la IP de tu Nest Hub. Puedes verla en Google Home → dispositivo → ajustes → información del dispositivo.
4. Se abrirá el [panel de controles](http://127.0.0.1:19876/). Pulsa **Mostrar en el Nest**.
5. Ajusta el reloj y disfruta la galería. Las nuevas colecciones se descargan en segundo plano.

La IP se guarda en `device.json`, un archivo local excluido de Git. También puedes copiar `device.example.json` a `device.json` y editarlo antes de iniciar.

Para salir temporalmente, pulsa **Volver a la pantalla habitual**. Este botón pausa la recuperación automática; **Mostrar en el Nest** la reanuda. Para cerrar el servicio y terminar la sesión, abre **`detener.cmd`**.

No se instala un servicio de Windows ni se configura el arranque automático del equipo.

## Instalar con ayuda de una IA

Abre [PROMPT_PARA_IA.txt](PROMPT_PARA_IA.txt), copia su contenido en la IA que prefieras y adjunta el ZIP del proyecto o el enlace de tu repositorio. El prompt pide ayuda para instalar, configurar y personalizar la pantalla, adaptándose a si esa IA puede trabajar en tu equipo o solo darte instrucciones.

## Uso desde terminal y Raspberry Pi

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python launcher.py --target 192.168.1.100
```

Sustituye la IP de ejemplo por la de tu dispositivo. En Linux o Raspberry Pi, con Python 3.12+ y `curl`:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python launcher.py --target 192.168.1.100 --no-browser
```

El proyecto está probado en Windows con un Google Nest Hub. El traslado a Raspberry Pi está previsto por su arquitectura, pero no se ha probado en un equipo físico. El panel escucha solo en el equipo anfitrión; en una Pi con escritorio puedes abrirlo en su navegador local.

## Cómo funciona

```mermaid
flowchart LR
  F["Bing · NASA · ESA/Hubble"] --> C["Galería local en el anfitrión"]
  C --> V["Visor web con reloj"]
  P["Panel local de controles"] --> V
  V --> N["Nest Hub mediante DashCast"]
```

- **19876, solo localhost:** controles y cambios de configuración.
- **19875, interfaz de la red local:** página del reloj y fotografías para el Nest.
- **8008 y 8009 del Nest:** identificación y comunicación Cast.
- **`state/`:** ajustes, estado de las colecciones y registros locales.
- **`web/assets/remote-*.jpg`:** imágenes descargadas. No se incluyen al compartir el código.

El panel no está diseñado para publicarse en Internet. Las operaciones de control requieren una petición desde su origen local. No se cambian reglas del router, firewall ni contraseñas.

La caché conserva hasta 24 imágenes de Bing, 30 de NASA, 18 de Hubble y 12 de APOD, además de las cuatro imágenes iniciales. Las descargas se limitan a 12 MB por imagen, se validan y se reducen a un máximo de 1920 × 1280. Los archivos que dejan de utilizarse se eliminan después de un margen de un día.

Los créditos requeridos siguen visibles aunque se oculte el título y crédito opcional. Cada imagen conserva su fuente; las de Hubble incluyen el enlace a la licencia y una indicación del encuadre adaptado.

## Límites y solución de problemas

- **Al apagar o suspender el anfitrión:** deja de estar disponible el servicio. Para uso continuo, hace falta un equipo que permanezca encendido.
- **Al deslizar para salir:** si la recuperación está habilitada, suele volver en aproximadamente un minuto. La prueba inicial tardó unos 34 segundos. No sustituye otro receptor Cast activo.
- **Si no conecta:** comprueba que ambos equipos estén en la misma red, que la IP sea correcta y que no estén en una red de invitados con aislamiento. Si Windows pregunta por el acceso de Python, permite únicamente la red privada que utilizas.
- **Si cambia la IP:** detén el servicio y actualiza `device.json`, o inicia con `--target NUEVA_IP`.
- **Si una fuente falla:** continúa la galería guardada. El panel muestra el aviso y permite reintentar. APOD puede no añadir fotos durante una tanda por los derechos indicados o el formato disponible.
- **Compatibilidad Cast:** depende de PyChromecast y del receptor externo DashCast. Cambios de Google o del receptor pueden afectar su funcionamiento.

## Desarrollo y verificación

```powershell
.venv\Scripts\python -m py_compile app.py feeds.py launcher.py cast_display.py
.venv\Scripts\python verify_feeds.py
.venv\Scripts\python verify_http.py
node --check web/display.js
node --check web/control.js
node verify_rotation.cjs
```

Node.js se utiliza solo para verificar el visor; no hace falta para ejecutar la aplicación. Las pruebas de fuentes usan imágenes de prueba y fallos de red simulados. No se conectan a tu Nest.

Consulta [la validación inicial](docs/VALIDACION.md) y [las fuentes y sus condiciones](docs/SOURCES.md).

## Compartir en GitHub

Esta carpeta contiene el código, las dependencias y cuatro imágenes iniciales con su procedencia en `gallery.json`. Quedan excluidos la configuración del dispositivo, los registros, el entorno Python y las imágenes obtenidas de las fuentes dinámicas.

Puedes crear un repositorio vacío en GitHub y subir el contenido de esta carpeta, o usar Git desde su directorio:

```sh
git init -b main
git add .
git commit -m "Initial release: art and clock for Nest Hub"
git remote add origin URL_DE_TU_REPOSITORIO
git push -u origin main
```

Antes de publicar, revisa `git status`. La licencia MIT se aplica al código propio; las fotografías y dependencias conservan sus condiciones, descritas en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
