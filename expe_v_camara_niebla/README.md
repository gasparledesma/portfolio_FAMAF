# Cámara de niebla — Física Experimental V

Notebook en Python (`analisis_camara_niebla.ipynb`) para detectar, clasificar y contar trazas en videos de una cámara de niebla. Lo armé originalmente en Google Colab y lo limpié para que corra en local (Windows o Linux) sin depender de rutas de Drive.

## Qué hace

El procesamiento sigue esta cadena por fotograma:

1. Recorte de una región de interés (ROI) para dejar afuera reflejos de las paredes y la base.
2. Escala de grises, ecualización adaptativa `CLAHE`, filtro `Top-Hat` y suavizado gaussiano.
3. Sustracción de fondo con `MOG2` (con 5 segundos de precalentamiento antes de empezar a contar).
4. Cada medio segundo (`round(fps / 2)`), umbralización binaria, apertura/cierre morfológico y ajuste de elipses sobre los contornos detectados.
5. Clasificación por área, longitud, relación de aspecto (`eje_mayor / eje_menor`), solidez y defectos de convexidad en seis categorías: partícula alfa, muón/antimuón cósmico, transformación/dispersión, electrón relativista, electrón NR y fotoelectrón.
6. Seguimiento espacial simple (`memoria_trazas`) para no contar dos veces la misma traza mientras persiste en pantalla.

Al final guarda el video anotado, un CSV con el registro temporal (`datos_conteo_6cat.csv`) y el gráfico de tasas en PNG y PDF. La última celda busca hasta 10 fotogramas con trazas alfa y guarda recortes del ROI.

## Ejemplos de salida

Capturas tomadas del video de laboratorio con el script auxiliar de la última celda:

![Traza candidata a partícula alfa](./capturas/alfa_candidata_6.jpg)
*Ejemplo de detección de una traza recta y gruesa candidata a partícula alfa.*

![Detección de alfa y electrón ignorando gota central](./capturas/alfa_electron_1.jpg)
*Detección simultánea de una traza candidata a alfa y un electrón; la gota de condensación redondeada del centro queda descartada por el filtro de relación de aspecto.*

## Limitaciones y qué queda por mejorar

El método es sensible a los umbrales fijados a mano, a cambios de iluminación y a gotas de condensación parecidas a trazas. Cuando dos trayectorias se cruzan o una traza larga dura varios segundos, el conteo puede desviarse.

Para mejorarlo más adelante, la idea es combinar dos cosas:
- Usar un clasificador convolucional entrenado con recortes etiquetados de trazas (en la misma línea que el trabajo final de Redes Neuronales con Fashion-MNIST) en lugar de depender solo de reglas geométricas.
- Aplicar teoría de grafos para vincular detecciones en fotogramas sucesivos como nodos y reconstruir trazas completas antes de contarlas.

## Uso

Configurar `VIDEO_PATH` en la primera celda (por defecto `data/video_lab.mp4`) y ejecutar el notebook. Los resultados se escriben en `resultados/`.

Dependencias: `opencv-python`, `numpy`, `pandas`, `matplotlib`.
