# Portfolio FAMAF-UNC

Trabajos prácticos y proyectos de programación y física experimental que hice durante la carrera en la Facultad de Matemática, Astronomía, Física y Computación (Universidad Nacional de Córdoba).

## Contenido

| Carpeta | Materia | Herramientas |
|---|---|---|
| [`redes_neuronales/`](./redes_neuronales/) | Redes Neuronales | Python, PyTorch, NumPy, Matplotlib |
| [`expe_v_camara_niebla/`](./expe_v_camara_niebla/) | Física Experimental V (cámara de niebla) | Python, OpenCV, NumPy, Pandas |
| [`metodos_numericos/`](./metodos_numericos/) | Métodos Numéricos | Fortran 90, GNUplot, Bash |
| [`electronica_cuantica_molecular/`](./electronica_cuantica_molecular/) | Electrónica Cuántica Molecular | Fortran 90, GNUplot |

## Redes Neuronales

Notebooks en Python/Jupyter desde integradores numéricos de ecuaciones diferenciales (Euler, RK4) y modelos biofísicos (Integrate and Fire, Izhikevich, Hodgkin-Huxley, Lorenz) hasta redes en PyTorch (perceptrón, autoencoder denso, clasificación Fashion-MNIST y autoencoder convolucional).

En [`redes_neuronales/tf_autoencoder_clasificador_convolucional/`](./redes_neuronales/tf_autoencoder_clasificador_convolucional/) está el trabajo final de la materia: se entrena un autoencoder convolucional (`z = 128`, 412.801 parámetros, MSE en test `0.00734`) y se compara el uso de ese encoder para clasificar Fashion-MNIST bajo cuatro configuraciones (214.634 parámetros totales):

| Esquema | Parámetros entrenables | Val. Acc | Test Acc | Test Loss |
|---|---:|---:|---:|---:|
| Fine-tuning pre-entrenado | 214.634 | 91,02 % | 90,51 % | 0,2600 |
| Scratch (sin pre-entrenar) | 214.634 | 90,73 % | 90,16 % | 0,2698 |
| Pre-entrenado congelado | 8.906 | 84,67 % | 83,94 % | 0,4445 |
| Aleatorio congelado | 8.906 | 80,87 % | 80,09 % | 0,5494 |

El repositorio incluye el notebook, el script `train_and_evaluate.py`, los JSON con métricas y matrices de confusión y los gráficos en `graficos/`. El informe escrito que se entregó para la materia no se sube.

## Cámara de niebla (Física Experimental V)

En [`expe_v_camara_niebla/`](./expe_v_camara_niebla/) está [`analisis_camara_niebla.ipynb`](./expe_v_camara_niebla/analisis_camara_niebla.ipynb), un programa con OpenCV para detectar y contar trazas de partículas en video. Aplica `CLAHE`, filtro `Top-Hat`, sustracción de fondo `MOG2` y filtros morfológicos dentro de un ROI recortado, ajusta elipses sobre cada contorno cada medio segundo y clasifica en seis categorías (alfa, muón/antimuón, dispersión/transformación, electrón relativista, electrón NR y fotoelectrón).

Como depende de umbrales fijos y seguimiento espacial simple, todavía tiene errores de conteo ante gotas de condensación, cambios de luz o cruces entre trazas. La idea para una versión futura es reemplazar las reglas manuales por una red convolucional similar a la del trabajo final de Redes Neuronales y usar teoría de grafos para reconstruir las trayectorias a lo largo de los frames.

No se suben los videos originales ni los procesados por tamaño.

## Métodos Numéricos

Implementaciones en Fortran 90 con gráficos en GNUplot: búsqueda de raíces (bisección, Newton-Raphson, regula falsi, secante), interpolación de Lagrange y Newton, integración numérica (trapecio, Simpson, FHIP) y cubic spline.

## Electrónica Cuántica Molecular

Simulaciones en Fortran 90 y GNUplot: función de Green y densidad de estados (DOS/LDOS), estados resonantes, péndulos acoplados (1, 2, 3 y N), orbitales atómicos y transporte cuántico (DQD, RTD, DBRTD).
