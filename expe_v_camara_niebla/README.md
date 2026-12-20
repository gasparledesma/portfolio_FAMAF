# Física Experimental V — Conteo de Partículas en Cámara de Niebla

Notebook de análisis de video desarrollado originalmente en **Google Colab** para la detección, clasificación y conteo automático de trazas de radiación en una cámara de niebla.

> **Nota:** El código en [`Camara_Niebla_Conteo.ipynb`](./Camara_Niebla_Conteo.ipynb) se publica **tal como fue creado originalmente**, sin modificaciones.

---

## 🧩 Estructura del notebook

1. **Bloque 1 — Entorno y rutas:** montaje de Google Drive, carga del video y configuración de la salida.
2. **Bloque 2 — Parámetros calibrados y ROI:** selección de ventana temporal, recorte de región de interés (ROI) en la zona oscura, sustractor de fondo `MOG2` y realce de contraste `CLAHE`.
3. **Bloque 3 — Árbol de decisión geométrico:** operaciones morfológicas, detección de contornos, ajuste de elipses y clasificación según área, longitud, excentricidad y solidez en 6 categorías (muón/antimuón cósmico, electrón relativista, transformación/dispersión, electrón NR, fotoelectrón y partícula alfa).
4. **Bloque 4 — Resultados y exportación:** resumen de conteos, gráficos y guardado de resultados en Drive.
5. **Celda adicional — Captura de eventos alfa:** búsqueda y guardado de fotogramas con trazas alfa reales filtrando gotas de condensación.

---

## ⚠️ Limitaciones conocidas

Al depender exclusivamente de filtros por fotograma y reglas geométricas fijas, el método presenta errores de conteo ante:
- Gotas de condensación o reflejos con geometría similar a una traza.
- Fragmentación o persistencia de una misma partícula en múltiples fotogramas.
- Cruces o superposición de trazas.

## 🔮 Mejoras futuras propuestas

- **Red neuronal convolucional (CNN):** reutilizar el esquema de clasificación de imágenes aplicado en el [Trabajo Final de Redes Neuronales](../redes_neuronales/tf_autoencoder_clasificador_convolucional/) (Fashion-MNIST) para clasificar recortes de trazas aprendiendo características visuales en lugar de depender solo de umbrales manuales.
- **Teoría de grafos:** representar las detecciones en fotogramas sucesivos como vértices de un grafo y vincularlas mediante aristas según proximidad espacio-temporal y orientación, para reconstruir trayectorias completas y reducir el doble conteo.

## 🔧 Requisitos

```bash
pip install opencv-python numpy matplotlib pandas
```

El notebook está pensado para ejecutarse en **Google Colab** con el video almacenado en Google Drive.
