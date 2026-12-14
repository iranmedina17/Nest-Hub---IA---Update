# Créditos y contenido de terceros

La licencia MIT del código no concede derechos sobre fotografías, nombres o marcas de terceros. Este proyecto no implica respaldo de Google, Microsoft, NASA o ESA.

## Imágenes iniciales incluidas

| Archivo | Identificador de NASA | Crédito | Fuente |
| --- | --- | --- | --- |
| `tierra-luna.jpg` | art002e021278 | NASA | https://images.nasa.gov/details/art002e021278 |
| `nebulosa-carina.jpg` | carina_nebula | NASA / ESA / CSA / STScI | https://images.nasa.gov/details/carina_nebula |
| `aurora.jpg` | iss030e119777 | NASA / ISS | https://images.nasa.gov/details/iss030e119777 |
| `paisaje-orbital.jpg` | iss045e013851 | NASA / ISS | https://images.nasa.gov/details/iss045e013851 |

Los títulos mostrados están traducidos o resumidos. Las imágenes se ajustan al encuadre del visor. Los detalles de procedencia también se conservan en `gallery.json`. Uso de medios de NASA: https://www.nasa.gov/nasa-brand-center/images-and-media/

## Colecciones dinámicas

Las imágenes descargadas no se distribuyen con el repositorio ni con el ZIP. La aplicación conserva los créditos y enlaces de cada fuente en su manifiesto local.

- **Bing:** únicamente se descargan fondos que el archivo de Bing marca con `wp: true`. Se utilizan como fondo personal y se conserva el copyright indicado. No se concede permiso para redistribuir esas fotografías. Microsoft explica las opciones de descarga y sus restricciones en https://support.microsoft.com/en-us/bing/explore-the-homepage
- **NASA Image and Video Library:** se mantiene el crédito de NASA y del fotógrafo si está indicado. Se filtran menciones explícitas de copyright ajeno. https://images.nasa.gov/ y https://www.nasa.gov/nasa-brand-center/images-and-media/
- **ESA/Hubble:** se mantiene completo el crédito publicado en la página de la imagen, el enlace a la fuente y a CC BY 4.0. El visor indica el encuadre adaptado. https://esahubble.org/copyright/ y https://creativecommons.org/licenses/by/4.0/
- **NASA APOD:** se omiten vídeos, obras con un campo copyright no vacío y fotos sin un crédito institucional compatible. No se presupone que toda fotografía publicada en APOD sea de dominio público. https://science.nasa.gov/mission/apod/

## Dependencias

Se instalan mediante `pip` desde PyPI; no se incluyen sus binarios ni su código en este repositorio.

- PyChromecast: https://github.com/home-assistant-libs/pychromecast
- DashCast, receptor utilizado por su controlador: https://github.com/home-assistant-libs/pychromecast/blob/master/pychromecast/controllers/dashcast.py
- Pillow: https://python-pillow.github.io/
- Beautiful Soup: https://www.crummy.com/software/BeautifulSoup/
- curl, programa externo del sistema: https://curl.se/

Cada dependencia conserva su licencia, disponible en su distribución y proyecto oficial. Google Nest, Google Cast y las demás marcas citadas pertenecen a sus titulares.
