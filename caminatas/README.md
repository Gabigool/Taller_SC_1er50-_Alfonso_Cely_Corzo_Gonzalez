# Simulación de Caminatas Aleatorias — Punto 2

Simulación computacional de caminatas aleatorias simétricas en 1D, 2D y 3D, usando el generador congruencial lineal (LCG) implementado en `pseudorandom_lib`.
Simulación implementada como Punto 2 del Taller 1 de Simulacion de Computadores.
Universidad Pedagogica y Tecnologica de Colombia, 2026.

---

## Requisitos

- Python 3.8 o superior
- Jupyter Notebook o JupyterLab
- Librerías: `numpy`, `matplotlib`, `scipy`, `pandas`

Instalación de dependencias:

```bash
pip install numpy matplotlib scipy pandas jupyter
```

---

## Estructura de carpetas

La carpeta `caminatas` debe estar al mismo nivel que `pseudorandom_lib`:

```
TALLER_SC_1ER50%/
├── caminatas/
│   └── Simulación_de_Caminatas_Aleatorias.ipynb
└── pseudorandom_lib/
    ├── generators/
    └── validators/
```

---

## Configuración antes de ejecutar

Al inicio del notebook se encuentra el bloque de configuración principal:

```python
SEED  = None   # Semilla del generador
STEPS = 1_000_000
RUNS  = 100
```

**Para reproducir resultados exactos**, asigna un entero a `SEED`:

```python
SEED = 42
```

**Para resultados distintos en cada ejecución**, déjala en `None`, el sistema usará la hora actual como semilla automáticamente.

---

## Ejecución

1. Abre el notebook en Jupyter
2. Ajusta `SEED`, `STEPS` y `RUNS` según sea necesario
3. Ejecuta todas las celdas en orden (`Kernel > Restart & Run All`)

> **Nota:** Con `RUNS = 100` y `STEPS = 1_000_000` el tiempo de ejecución total es de aproximadamente 18 minutos. Para pruebas rápidas se recomienda reducir `STEPS` a `10_000`.

---

## Funciones principales

| Función | Descripción |
|---|---|
| `linear_congruential(seed, n)` | Genera `n` números pseudoaleatorios U(0,1) usando el LCG. Importada desde `pseudorandom_lib`. |
| `simulate_1d(base_seed, steps, runs)` | Ejecuta `runs` réplicas de la caminata aleatoria en 1D. Retorna posiciones finales, trayectoria de la réplica 0 y conteo de retornos al origen en el paso 1.000 |
| `simulate_2d(base_seed, steps, runs)` | Ejecuta `runs` réplicas de la caminata aleatoria en 2D con cuatro direcciones equiprobables. Retorna los mismos datos que `simulate_1d` pero con posiciones en dos componentes (x, y). |
| `simulate_3d(base_seed, steps, runs)` | Ejecuta `runs` réplicas de la caminata aleatoria en 3D con seis direcciones equiprobables. Retorna los mismos datos que `simulate_1d` pero con posiciones en tres componentes (x, y, z). |
| `return_prob_1d(n)` | Calcula la probabilidad teórica de retorno al origen en `n` pasos en 1D mediante la fórmula binomial. |
| `return_prob_2d(n)` | Calcula la probabilidad teórica de retorno al origen en `n` pasos en 2D. |
| `return_prob_3d(n)` | Calcula la probabilidad teórica de retorno al origen en `n` pasos en 3D mediante suma sobre todas las combinaciones posibles de pasos por eje. |

---

## Salidas generadas

El notebook produce las siguientes salidas:

- Resultados de las 6 pruebas estadísticas de validación del generador LCG
- Trayectorias representativas en 1D, 2D y 3D (1.000 y 1.000.000 de pasos)
- Histograma de posiciones finales en 1D con curva normal teórica superpuesta
- Scatter plot y heatmap de posiciones finales en 2D
- Proyecciones ortogonales (XY, XZ, YZ) de posiciones finales en 3D
- Cuadro comparativo de eficiencia computacional entre dimensiones
- Gráficos comparativos de tiempo, memoria y probabilidad de retorno

---

## Referencia del generador

El generador LCG utiliza los parámetros:

- `a = 1.664.525`
- `b = 1.013.904.223`  
- `m = 2³²`

Para más detalles sobre la implementación y validación del generador, consultar el README de `pseudorandom_lib`.