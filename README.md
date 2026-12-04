# Unidor y compresor de PDFs

Aplicación de escritorio para unir y comprimir archivos PDF, o convertirlos a Markdown. Permite ordenar documentos antes de procesarlos y seleccionar dónde guardar el resultado.

<img width="522" height="572" alt="{835DA99D-F035-4ED4-96C6-4A1C21DA8CFB}" src="https://github.com/user-attachments/assets/995387f6-08a7-4993-9bb4-709d389a4e97" />

## Funcionalidades

- **Unir varios PDF** en el orden que elijas.
- **Comprimir un PDF** sin necesidad de combinarlo con otros.
- **Convertir uno o varios PDF a Markdown**, intentando conservar títulos, texto, listas, tablas, enlaces, estilos e imágenes. Las imágenes se guardan en una carpeta junto al archivo `.md`.
- **Cuatro niveles de compresión:** sin compresión, baja, media y alta.
- Los niveles comprimidos optimizan las imágenes incrustadas; la compresión alta puede reducir su resolución y calidad.
- **Ordenar documentos** arrastrándolos en la lista antes de procesarlos.
- **Añadir archivos desde el explorador integrado**, navegar por carpetas y seleccionar varios PDF.
- **Arrastrar varios PDF desde el escritorio** directamente a la ventana de la aplicación.
- **Elegir la carpeta y el nombre del archivo de salida.** La extensión `.pdf` se añade automáticamente si hace falta y se pide confirmación antes de reemplazar un archivo existente.
- **Indicador de progreso** durante el procesamiento y la descarga de actualizaciones.
- **Interfaz adaptable** al modo claro u oscuro del sistema.
- **Actualizaciones automáticas** en las versiones oficiales para Windows y Linux x86-64.

## Descargar y ejecutar

1. Abre la página de [Releases](https://github.com/alperonoberto/unidor_pdfs/releases).
2. Descarga el archivo correspondiente a tu sistema:
   - Windows: `unir_pdfs-windows-amd64.exe`
   - Linux x86-64: `unir_pdfs-linux-amd64`
3. Ejecuta el archivo descargado. La aplicación es portable y no requiere una instalación tradicional.

En Windows, SmartScreen puede mostrar un aviso al ejecutar un archivo descargado. Asegúrate de obtenerlo desde la página oficial de Releases antes de continuar.

## Cómo usarla

1. Pulsa **Agregar PDFs** y selecciona uno o varios archivos, navega desde el explorador integrado o arrastra archivos PDF desde el escritorio a la ventana.
2. Si seleccionaste varios documentos, arrástralos en la lista para establecer el orden. Usa **Eliminar selección** o **Limpiar lista** si necesitas modificarla.
3. Pulsa **Procesar PDF(s)** para unir o comprimir y selecciona el nivel de compresión, o pulsa **Convertir a Markdown** para crear un `.md` con los PDF seleccionados.
4. Elige la carpeta y el nombre del archivo de salida.
5. Espera a que termine el procesamiento; la aplicación confirmará dónde guardó el resultado.

Con un único archivo seleccionado, la aplicación genera una versión comprimida. Con varios archivos, los combina y optimiza en un solo PDF.

Al convertir varios PDF, se crea un único documento Markdown en el orden de la lista. Las imágenes extraídas se guardan en una carpeta complementaria junto al `.md`. La detección de tablas, listas y encabezados es heurística y depende de la estructura del PDF; los documentos escaneados requieren OCR, que no está incluido.

## Actualizaciones automáticas

Las versiones oficiales para Windows y Linux x86-64 comprueban si hay una actualización al iniciarse. Solo se ofrecen versiones estables; se omiten borradores y versiones preliminares, como `beta` o `rc`. Si hay una actualización disponible, puedes aceptar su descarga e instalación desde la aplicación. Se muestra el progreso y la aplicación se reinicia al finalizar.

Para instalarla automáticamente, la aplicación necesita permiso de escritura en la carpeta donde se encuentra el ejecutable. También puedes descargar manualmente la versión más reciente desde [Releases](https://github.com/alperonoberto/unidor_pdfs/releases).

## Tecnologías

- [Python](https://www.python.org/)
- [CustomTkinter](https://customtkinter.tomschimansky.com/) para la interfaz
- [PyMuPDF](https://pymupdf.readthedocs.io/) para procesar y optimizar documentos PDF
- [PyInstaller](https://pyinstaller.org/) para generar los ejecutables portables

## Desarrollo local

Instala las dependencias con `python -m pip install -r requirements.txt`. Desde la raíz del repositorio, ejecuta la aplicación con:

```bash
PYTHONPATH=src python -m unidor_pdfs.unir_pdfs
```

Las pruebas se ejecutan con `PYTHONPATH=src python -m unittest discover -s tests`.

## Contribuciones

Las contribuciones son bienvenidas. Para informar de un error o proponer una mejora, abre un [Issue](https://github.com/alperonoberto/unidor_pdfs/issues) o envía un Pull Request.
