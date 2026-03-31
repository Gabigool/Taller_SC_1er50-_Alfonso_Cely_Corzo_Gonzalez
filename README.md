# Taller de Simulación de Computadores — 1er 50%

Proyecto integrado de simulación computacional que desarrolla técnicas fundamentales de métodos de Montecarlo, generación de números pseudoaleatorios y modelado estocástico de fenómenos complejos.

**Universidad Pedagógica y Tecnológica de Colombia (UPTC)**  
*Noveno Semestre — 2026*

---

## Descripción General

Este taller comprende tres puntos que se construyen de forma integrada:

1. **Punto 2 — Caminatas Aleatorias** (`caminatas/`)
2. **Punto 3 — Librería de Números Pseudoaleatorios** (`pseudorandom_lib/`) — *Base común para los demás puntos*
3. **Punto 4 — Simulación Epidemiológica (SEIR)** (`episim/`)

---

## Estructura del Proyecto

```
Taller_SC_1er50%/
├── README.md                           # Este archivo
├── caminatas/                          # Punto 2: Simulación de Caminatas Aleatorias
│   ├── README.md
│   └── Simulación_de_Caminatas_Aleatorias.ipynb
├── pseudorandom_lib/                   # Punto 3: Librería de Generación y Validación
│   ├── README.md
│   ├── app.py                          # Interfaz gráfica interactiva
│   ├── main.py                         # Ejecución por línea de comandos
│   ├── generators/                     # Generadores (LCG, cuadrados medios, etc.)
│   ├── distributions/                  # Transformaciones de distribución
│   ├── validators/                     # Pruebas estadísticas de uniformidad
│   ├── utils/                          # Herramientas auxiliares
│   ├── seeds/                          # Semillas precargadas para reproducibilidad
│   └── graficas/                       # Salidas de visualizaciones
└── episim/                              # Punto 4: Simulación Epidemiológica SEIR
    ├── README_EpiSim.md
    ├── episim.py                       # Modelo SEIR estocástico
    ├── generate_plots.py               # Generación de gráficos
    ├── episim_config.csv               # Configuración de escenarios
    ├── parametros.csv                  # Parámetros ajustables
    └── outputs/                        # Gráficos y figuras generadas
```

---

## Componentes Principales

### 1. **Caminatas Aleatorias** — `caminatas/`

Simulación computacional de **caminatas aleatorias simétricas** en una, dos y tres dimensiones. Implementa réplicas independientes que rastrean la posición de partículas que se mueven aleatoriamente paso a paso.

**Características:**
- Simulaciones en 1D, 2D y 3D con equiprobabilidad de direcciones
- Cálculo de probabilidades teóricas de retorno al origen
- Análisis comparativo de eficiencia computacional entre dimensiones
- Visualización de trayectorias y distribuciones de posiciones finales
- Ejecutada como **Jupyter Notebook** para interactividad

**Dependencias internas:**
- Usa el generador LCG de `pseudorandom_lib/generators/` para la aleatoriedad

**Parámetros configurables:**
- `SEED`: Semilla para reproducibilidad (o `None` para aleatoriedad)
- `STEPS`: Número de pasos por caminata
- `RUNS`: Número de réplicas a simular

> **Nota:** Con parámetros estándar (1M pasos × 100 réplicas), la ejecución toma ~18 minutos.

---

### 2. **Librería de Números Pseudoaleatorios** — `pseudorandom_lib/`

Librería modular completa para **generación, validación y visualización** de secuencias pseudoaleatorias. Sirve como base computacional para los demás puntos del taller.

**Módulos incluidos:**

- **`generators/`** — Implementaciones de múltiples algoritmos generadores:
  - Congruencial Lineal (LCG)
  - Congruencial Multiplicativo
  - Congruencial Aditivo (Fibonacci retrasado)
  - Cuadrados Medios

- **`validators/`** — Seis pruebas estadísticas clásicas de uniformidad:
  - Prueba de Medias
  - Prueba de Varianza
  - Prueba Chi-cuadrado
  - Prueba Kolmogorov–Smirnov
  - Prueba de Póker
  - Prueba de Rachas

- **`distributions/`** — Transformaciones sobre secuencias uniformes `U(0,1)`:
  - Uniform`(a, b)`
  - Normal `N(μ, σ)` mediante inversa de CDF

- **`utils/`** — Herramientas auxiliares:
  - Carga y validación de semillas desde archivos
  - Reporte de calidad de semillas

- **Interfaz de usuario:**
  - `app.py` — GUI interactiva (Tkinter)
  - `main.py` — Ejecución desde consola

---

### 3. **Simulación Epidemiológica (SEIR)** — `episim/`

Simulación estocástica de propagación de enfermedades contagiosas usando el modelo **SEIR** modificado (Susceptible → Expuesto → Infectado → Recuperado). Implementa 1000 réplicas de Montecarlo que capturan la variabilidad natural de procesos epidemiológicos.

**Características:**
- Modelo compartimentalizado con cuatro estados dinámicos
- Parámetros estocásticos generados por LCG en `U(a,b)` por réplica
- Simulación de intervenciones: vacunación con efectividad variable
- Análisis comparativo entre escenarios con y sin intervención
- Generación automática de 6 figuras y 1 tabla de resultados
- Análisis de sensibilidad (tornado plot)

**Parámetros epidemiológicos estocásticos:**
- Tasa de contacto `beta ~ U(3.0, 5.0)` contactos/día
- Período de incubación `sigma⁻¹ ~ U(2, 5)` días
- Período infeccioso `gamma⁻¹ ~ U(7, 14)` días
- Probabilidad de transmisión `p ~ U(0.4, 0.6)` por contacto
- Tasa de vacunación y efectividad (variables según escenario)

**Salidas generadas:**
- Curvas epidémicas (evolución temporal de S, E, I, R)
- Comparación con/sin intervención
- Distribución del día de pico de infectados
- Análisis de sensibilidad a parámetros
- Tabla de estadísticas descriptivas

---

## Requisitos Generales

### Dependencias Python

```bash
pip install numpy scipy matplotlib pandas jupyter
```

- **`numpy`** — Cálculos numéricos (caminatas)
- **`scipy`** — Funciones estadísticas (validadores, distribuciones)
- **`matplotlib`** — Visualizaciones (todas las carpetas)
- **`pandas`** — Manipulación de datos (episim)
- **`jupyter`** — Para ejecutar notebooks (caminatas)

### Requisitos del Sistema

- **Python 3.8+**
- Las carpetas deben mantenerse en la estructura mostrada (referencias relativas entre puntos)

---

## Guía Rápida de Ejecución

### Punto 2 — Caminatas Aleatorias

```bash
# Abrir Jupyter y ejecutar el notebook
jupyter notebook caminatas/Simulación_de_Caminatas_Aleatorias.ipynb

# O con JupyterLab
jupyter lab caminatas/Simulación_de_Caminatas_Aleatorias.ipynb
```

Luego ajusta `SEED`, `STEPS` y `RUNS` al inicio del notebook y ejecuta todas las celdas.

---

### Punto 3 — Librería Pseudoaleatorios

**Opción 1: Interfaz Gráfica (recomendado para exploración)**
```bash
python pseudorandom_lib/app.py
```

**Opción 2: Línea de comandos**
```bash
python pseudorandom_lib/main.py
```

**Opción 3: Generador de gráficas**
```bash
python pseudorandom_lib/visualizations.py
```

La última opción genera gráficos automáticamente en `pseudorandom_lib/graficas/`.

---

### Punto 4 — Simulación Epidemiológica

```bash
# Ejecutar la simulación (genera estadísticas en consola)
python episim/episim.py

# Generar todos los gráficos (guardan en episim/outputs/)
python episim/generate_plots.py
```

---

## Relación entre Puntos

```
┌─────────────────────────────────────────────────────────┐
│  pseudorandom_lib (Punto 3)                             │
│  ┌──────────────────────────────────────────────────┐   │
│  │  • Generador LCG                                │   │
│  │  • Validadores (6 pruebas estadísticas)        │   │
│  │  • Transformaciones de distribución             │   │
│  └──────────────────────────────────────────────────┘   │
│         ▲                          ▲                     │
│         │ usa LCG                 │ usa LCG             │
│         │                          │                     │
│    ┌────┴──────┐              ┌────┴─────┐             │
│    │ Caminatas │              │  EpiSim  │             │
│    │(Punto 2)  │              │(Punto 4) │             │
│    └───────────┘              └──────────┘             │
└─────────────────────────────────────────────────────────┘
```

La librería `pseudorandom_lib` es el **núcleo computacional** que los otros dos puntos utilizan para:
- Generar números aleatorios de calidad
- Validar la calidad de las secuencias generadas
- Transformar uniformes a otras distribuciones

---

## Documentación Detallada

Cada carpeta principal contiene su propio `README.md` con información específica:

- [caminatas/README.md](caminatas/README.md) — Detalles de funciones, configuración y resultados esperados
- [pseudorandom_lib/README.md](pseudorandom_lib/README.md) — Documentación de generadores, validadores y API
- [episim/README_EpiSim.md](episim/README_EpiSim.md) — Documentación del modelo SEIR, parámetros y mecanismos estocásticos

---

## Salidas y Resultados

| Componente | Salidas Principales |
|---|---|
| **Caminatas** | 6 gráficos interactivos en Jupyter: trayectorias, histogramas, scatter plots, heatmaps, proyecciones 3D |
| **Pseudorandom Lib** | 8 figuras PNG en `graficas/`: distribuciones, histogramas, qq-plots, tests |
| **EpiSim** | 6 figuras PNG + 1 tabla en `outputs/`: curvas epidémicas, comparativas, análisis de sensibilidad |

---

## Recomendaciones de Uso

1. **Para reproducibilidad:** Asigna un entero a `SEED` (en caminatas) o usa el mismo archivo de parámetros (en episim)
2. **Para exploración:** Deja `SEED = None` (en caminatas) para resultados distintos en cada ejecución
3. **Para pruebas rápidas:** Reduce `STEPS` (caminatas) o ejecuta con parámetros pequeños
4. **Para producción:** Usa los parámetros estándar documentados en cada módulo

---

## Autores

Gabriel Santiago Cely Forero
Alec Fabian Corzo Salazar
Anthony Alejandro González Sánchez
Karina Lucero Alfonso Valderrama
UPTC, 2026
