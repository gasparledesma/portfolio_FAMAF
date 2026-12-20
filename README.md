# Portfolio Computacional y Experimental — FAMAF-UNC

Repositorio con trabajos prácticos, proyectos de física experimental y redes neuronales desarrollados durante la carrera en la **Facultad de Matemática, Astronomía, Física y Computación — Universidad Nacional de Córdoba (FAMAF-UNC)**.

---

## 📁 Estructura del repositorio

| Carpeta | Área / Materia | Herramientas principales |
|---------|----------------|------------------------|
| [`redes_neuronales/`](./redes_neuronales/) | Redes Neuronales (Guías, TP2 y Trabajo Final) | Python, PyTorch, TorchVision, NumPy, Matplotlib |
| [`expe_v_camara_niebla/`](./expe_v_camara_niebla/) | Física Experimental V — Cámara de niebla | Python, OpenCV, NumPy, Pandas, Google Colab |
| [`metodos_numericos/`](./metodos_numericos/) | Métodos Numéricos | Fortran 90, GNUplot, Bash |
| [`electronica_cuantica_molecular/`](./electronica_cuantica_molecular/) | Electrónica Cuántica Molecular (ECM) | Fortran 90, GNUplot |

---

## 🧠 Redes Neuronales

Implementaciones en **Python/Jupyter** que abarcan desde modelos biofísicos y sistemas dinámicos hasta aprendizaje profundo con **PyTorch**:

- **Integración numérica de ODEs:** Euler y Runge-Kutta de 4.º orden (RK4).
- **Modelos de neuronas biológicas y caos:** Integrate and Fire, Izhikevich (red estocástica), Hodgkin-Huxley y atractor de Lorenz.
- **Redes neuronales con PyTorch:** Perceptrón (OR/XOR), Autoencoder denso, Clasificador MLP (TP2) y Autoencoder Convolucional (Guía 12).

### 🏆 Trabajo Final Integrador (2026) — Autoencoder y Clasificador Convolucional (Fashion-MNIST)

Ubicado en [`redes_neuronales/tf_autoencoder_clasificador_convolucional/`](./redes_neuronales/tf_autoencoder_clasificador_convolucional/).  
Se entrena un **autoencoder convolucional profundo** (dimensión latente `z = 128`, 412.801 parámetros, pérdida MSE en test = **0.00734**) y luego se reutiliza su encoder para comparar cuatro esquemas de clasificación sobre **Fashion-MNIST** (214.634 parámetros totales):

| Esquema | Parámetros entrenables | Val. Accuracy | Test Accuracy | Test Loss |
|---------|------------------------:|--------------:|--------------:|----------:|
| **3. Fine-tuning pre-entrenado** | 214.634 | 91,02 % | **90,51 %** | **0,2600** |
| **2. Scratch (sin pre-entrenar)** | 214.634 | 90,73 % | 90,16 % | 0,2698 |
| **1. Pre-entrenado congelado** | 8.906 | 84,67 % | 83,94 % | 0,4445 |
| **4. Aleatorio congelado** | 8.906 | 80,87 % | 80,09 % | 0,5494 |

Se incluyen el notebook final (`tf_autoencoder_clasificador_convolucional.ipynb`), el script de entrenamiento y evaluación (`train_and_evaluate.py`), las métricas en JSON (`results_summary.json`, `confusion_matrices.json`) y las figuras generadas en `graficos/`.

> *Nota:* El informe escrito entregado para la materia no se incluye en este repositorio público para evitar usos indebidos o problemas de similitud en futuras cursadas.

---

## 🌫️ Física Experimental V — Conteo de Partículas en Cámara de Niebla

Ubicado en [`expe_v_camara_niebla/`](./expe_v_camara_niebla/).

Notebook de Google Colab ([`Camara_Niebla_Conteo.ipynb`](./expe_v_camara_niebla/Camara_Niebla_Conteo.ipynb)) subido **tal como fue desarrollado originalmente (sin modificaciones al código)** para detectar, clasificar y contar trazas de partículas en video de una cámara de niebla:

- **Procesamiento de video:** reducción/selección temporal de fotogramas y recorte de región de interés (ROI) para aislar la zona oscura de observación.
- **Filtrado y realce:** sustracción de fondo con `MOG2`, ecualización adaptativa `CLAHE` y operaciones morfológicas.
- **Clasificación geométrica:** ajuste de elipses sobre contornos filtrando por área, longitud, excentricidad y solidez para distinguir:
  - Muón / Antimuón cósmico
  - Electrón relativista
  - Transformación / Dispersión
  - Electrón no relativista (baja energía)
  - Fotoelectrón
  - Partícula Alfa

### ⚠️ Limitaciones actuales y hoja de ruta futura

El algoritmo clásico basado únicamente en filtros por fotograma y umbrales geométricos presenta **errores de conteo** (falsos positivos por gotas/reflejos, sobreconteo de trazas largas o confusión entre tipos de eventos).

Como mejora futura se plantea:
1. **Clasificación con Redes Neuronales Convolucionales (CNN):** adaptar el enfoque de visión por computadora utilizado en el Trabajo Final de Redes Neuronales (Fashion-MNIST) para reconocer la morfología real de cada tipo de traza en lugar de depender solo de umbrales fijos.
2. **Teoría de Grafos para reconstrucción de trazas:** modelar las detecciones a lo largo del tiempo como nodos y aristas en un grafo espacio-temporal para unir segmentos pertenecientes a la misma partícula, resolver cruces y lograr un conteo más robusto y preciso.

---

## 🔬 Métodos Numéricos

Implementaciones en **Fortran 90** con visualización en **GNUplot**:

- Búsqueda de raíces (Bisección, Newton-Raphson, Regula Falsi, Secante)
- Interpolación de Lagrange y Newton
- Integración numérica (Trapecio, Simpson, FHIP)
- Cubic Spline

---

## ⚛️ Electrónica Cuántica Molecular (ECM)

Simulaciones numéricas de sistemas cuánticos en **Fortran 90** con gráficos en **GNUplot**:

- Función de Green y densidad de estados (DOS / LDOS)
- Estados resonantes y transmisión cuántica
- Sistemas de péndulos acoplados (1, 2, 3 y N péndulos)
- Orbitales atómicos
- Transporte cuántico: Double Quantum Dot (DQD), RTD y DBRTD

---

## 🛠️ Tecnologías

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=flat&logo=pytorch&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat&logo=opencv&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat&logo=numpy&logoColor=white)
![Fortran](https://img.shields.io/badge/Fortran-734F96?style=flat&logo=fortran&logoColor=white)
![GNUplot](https://img.shields.io/badge/GNUplot-FF6600?style=flat)
