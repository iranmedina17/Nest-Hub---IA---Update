# Fuentes de imágenes

| Colección | Consulta | Frecuencia de revisión | Selección |
| --- | --- | --- | --- |
| Bing, portada diaria | `https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=8&mkt=es-ES` | Cada 12 horas | Últimos ocho fondos descargables; caché histórica limitada a 24 |
| NASA Image and Video Library | `https://images-api.nasa.gov/search` | Cada 12 horas | Tierra, horizonte, auroras y océanos; hasta 30 imágenes en caché |
| ESA/Hubble | `https://esahubble.org/images/feed/` | Cada 12 horas | Fotografías astronómicas; crédito completo leído de su página; hasta 18 en caché |
| NASA APOD | `https://science.nasa.gov/wp-json/wp/v2/apod-basic?per_page=25` | Cada 12 horas | Solo imágenes con crédito institucional compatible y sin copyright ajeno indicado; hasta 12 |

Bing publica un fondo nuevo cada día; NASA y Hubble no tienen por qué publicar contenido compatible en todas las consultas. La actualización descarga únicamente archivos nuevos y conserva imágenes anteriores hasta los límites indicados.

El archivo de Bing utilizado es público, pero no constituye una API con garantía de estabilidad. Su indicador `wp` se utiliza para omitir fondos no descargables. La explicación de Microsoft sobre los fondos personales y las restricciones de descarga está en [su soporte oficial](https://support.microsoft.com/en-us/bing/explore-the-homepage).

APOD cambió de API en 2026. La aplicación utiliza el endpoint nuevo descrito en la [guía oficial de NASA](https://api.nasa.gov/assets/files/apod/APOD-APIs-and-RSS-info.pdf), y no necesita una clave. Que una imagen aparezca en APOD no implica que NASA posea sus derechos: por eso puede haber cero incorporaciones compatibles en una tanda.

Los fondos de Hubble se usan conforme a [sus condiciones de crédito](https://esahubble.org/copyright/). Se descartan láminas identificadas como espectros, diagramas, comparaciones anotadas y conceptos artísticos. Se admiten fotos aproximadamente cuadradas, que el visor encuadra para llenar la pantalla.

## Revisión de Google y Windows

Para Microsoft se eligió Bing en lugar de depender de carpetas privadas de Windows Spotlight o de sus mecanismos internos. La colección se renueva y permite distinguir los fondos descargables.

Se revisó Google Earth View, cuya antigua colección pública de fondos dejó de estar disponible en 2024 ([referencia](https://9to5google.com/2024/01/29/google-shuts-down-earth-view-wallpaper-collection/)). No se añadió un espejo no oficial ni acceso a álbumes personales de Google Photos. Las vistas de nuestro planeta se obtienen de la biblioteca de NASA.

Los créditos, enlaces y límites completos están en [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). La licencia MIT del programa no cubre las fotografías.
