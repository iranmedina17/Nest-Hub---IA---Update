# Validación inicial

Fecha: 14 de diciembre de 2026. Entorno físico: Windows y un Google Nest Hub en la misma red local.

## Comprobado en el dispositivo

- Carga real del visor mediante Cast, confirmada por un aviso HTTP enviado desde el propio Nest.
- Vista de 1024 × 600 y reloj configurado a 168 px.
- Presentación de una imagen nueva de Bing con su crédito, además de las cuatro imágenes iniciales de NASA.
- Recuperación automática tras cerrar la sesión y volver al fondo de Google: aproximadamente 34 segundos, sin pulsar el botón de inicio.
- El botón de volver al fondo habitual pausa la recuperación; el botón de mostrar la reanuda.
- Colección inicial ampliada con Bing, NASA y Hubble. APOD consultado correctamente, sin incorporaciones compatibles en la primera tanda.

## Pruebas incluidas

`node verify_rotation.cjs` ejecuta el JavaScript real del visor en un entorno simulado. Comprueba veinte repeticiones de dos tandas sin duplicados, ausencia de repetición en la transición, continuidad al volver a abrir, incorporación de novedades sin cambiar el fondo actual y selección manual.

`python verify_feeds.py` comprueba descarga y validación en caché con imágenes simuladas, recuperación tras reiniciar, continuidad cuando fallan las fuentes y rechazo de rutas o fuentes fuera de las permitidas. No hace peticiones a Internet ni a un Nest.

`python verify_http.py` levanta los servidores en puertos locales temporales para comprobar la separación del control, la validación de ajustes y el acceso a archivos. No inicia Cast ni descarga imágenes.

También se comprobaron la sintaxis de Python y JavaScript, las dependencias con `pip check` y la separación entre el visor de red y el control local: peticiones de control desde el visor o sin el origen local reciben HTTP 403. Los registros y la configuración privada no se sirven como archivos.

## Alcance

La prueba física corresponde a un Nest Hub. No se ha comprobado en todos los modelos, versiones de firmware o redes. No se probó todavía el despliegue físico en Raspberry Pi ni la continuidad durante varias semanas. La compatibilidad del receptor externo DashCast y de las fuentes públicas puede cambiar.

No se incluyen registros de la red del usuario ni identificadores privados en esta distribución.
