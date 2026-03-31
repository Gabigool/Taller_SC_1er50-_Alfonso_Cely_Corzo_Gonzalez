# EpiSim — Simulación Montecarlo SEIR

Simulación estocástica de propagación de enfermedades contagiosas implementada como
Punto 4 del Taller 1 de Simulación de Computadores.
Universidad Pedagógica y Tecnológica de Colombia, 2026.

---

## Estructura del proyecto

```
episim/
├── episim.py               # Módulo principal: modelo SEIR estocástico
├── generate_plots.py       # Generación de gráficos y tablas
├── episim_config.csv       # Configuración de escenarios
├── parametros.csv          # Parámetros ajustables por archivo externo
├── outputs/                # Gráficos generados automáticamente
│   ├── figura1_curvas_epidemicas.png
│   ├── figura2_comparacion_vacunacion.png
│   ├── figura3_distribucion_pico_infectados.png
│   ├── figura4_total_infectados.png
│   ├── figura5_dia_control.png
│   ├── figura6_sensibilidad_tornado.png
│   └── tabla1_estadisticas_descriptivas.png
└── README.md               # Este archivo
```

> **Nota:** `pseudorandom_lib/` se encuentra al mismo nivel que `episim/` en la raíz del proyecto, no dentro de esta carpeta. `episim.py` la referencia mediante ruta absoluta basada en `__file__`.

---

## Requisitos

- Python 3.8 o superior
- `matplotlib`
- `scipy` (requerido por las pruebas estadísticas del generador)
- **Sin** `numpy` **ni** `random` — toda la aleatoriedad se genera vía LCG propio

---

## Uso rápido

```bash
# Ejecutar simulación completa (1.000 réplicas × 2 escenarios) y ver estadísticas en consola
python episim/episim.py

# Generar todos los gráficos (se guardan en episim/outputs/)
python episim/generate_plots.py
```

---

## Modelo SEIR modificado

La población de **N = 10.000 individuos** (con 10 infectados iniciales) se clasifica en cuatro estados:

| Estado | Descripción |
|---|---|
| **S** — Susceptibles | Pueden contagiarse |
| **E** — Expuestos | Infectados en período de incubación, aún no contagiosos |
| **I** — Infectados | Contagiosos activos |
| **R** — Recuperados/Removidos | Inmunes o fallecidos |

### Parámetros estocásticos

Todos los parámetros se generan con el LCG al inicio de cada réplica:

| Parámetro | Distribución | Descripción |
|---|---|---|
| `beta` (tasa de contacto) | U(3.0, 5.0) | Contactos diarios promedio por infectado |
| `sigma⁻¹` (incubación) | U(2, 5) | Días en estado E antes de pasar a I |
| `gamma⁻¹` (infeccioso) | U(7, 14) | Días en estado I antes de recuperar |
| `p` (transmisión) | U(0.4, 0.6) | Probabilidad de contagio por contacto |
| `tasa_vac` (vacunación) | U(0.30, 0.70) | Fracción de población vacunada |
| `efect_vac` (efectividad) | U(0.80, 0.95) | Reducción de susceptibilidad por vacuna |

> **Nota sobre escala de beta:** El enunciado define `beta ~ U(0.3, 0.5)` como tasa de contacto básico. La fórmula `floor(r × beta_max)` con `beta_max = 0.5` produce siempre 0 contactos, dado que `r < 1`. Se reescala a `beta_max = 10` con `beta ~ U(3, 5)`, manteniendo la proporción y permitiendo una dinámica epidémica coherente con R₀ ~ 2–5.

### Mecanismo estocástico diario (365 días × 1.000 simulaciones)

**Paso 1 — Generación estocástica de contactos:**
```
r1 ~ LCG  →  contactos = floor(r1 × beta_max)
```

**Paso 2 — Selección estocástica de susceptibles:**
Para cada contacto generado se selecciona aleatoriamente un individuo susceptible de la población.

**Paso 3 — Evaluación estocástica de transmisión:**
```
r2 ~ LCG
p_efectiva = p_base × factor_vacunación
SI r2 < p_efectiva  →  susceptible pasa a estado E
SI r2 ≥ p_efectiva  →  no hay contagio
```

**Progresión de estados (timers individuales pseudoaleatorios):**
- E → I: tras `floor(U(2, 5))` días
- I → R: tras `floor(U(7, 14))` días

---

## Generador pseudoaleatorio utilizado

**Método:** Congruencial Lineal (LCG)
**Clase:** `LCGStream`, implementada directamente en `episim.py`, replicando la fórmula de `congruential.py` del módulo `pseudorandom_lib` (Punto 3) para consumo incremental sin buffers.

**Fórmula:**
```
X_{n+1} = (1.664.525 × X_n + 1.013.904.223) mod 2^32
```

**Parámetros (Numerical Recipes):** `a = 1.664.525` | `c = 1.013.904.223` | `m = 2^32`

**Semilla por réplica:** `BASE_SEED × 1000 + k`, garantizando independencia entre réplicas.

### Orden de consumo del LCG por parámetro

Cada número pseudoaleatorio se consume exactamente una vez en orden secuencial dentro de la misma instancia de `LCGStream`:

| # | Parámetro / Uso | Método LCG | Rango generado | Función |
|---|---|---|---|---|
| 1 | Tasa de contacto (`beta`) | `lcg.uniform()` | U(3.0, 5.0) | `simular_seir()` |
| 2 | Período de incubación (`sigma⁻¹`) | `lcg.uniform()` | U(2.0, 5.0) | `simular_seir()` |
| 3 | Período infeccioso (`gamma⁻¹`) | `lcg.uniform()` | U(7.0, 14.0) | `simular_seir()` |
| 4 | Prob. de transmisión (`p_base`) | `lcg.uniform()` | U(0.4, 0.6) | `simular_seir()` |
| 5 | Tasa de vacunación | `lcg.uniform()` | U(0.3, 0.7) | `simular_seir()` |
| 6 | Efectividad de la vacuna | `lcg.uniform()` | U(0.80, 0.95) | `simular_seir()` |
| 7 | Contactos por infectado (día t) | `lcg.next()` | U(0, 1) → piso | `generar_contactos()` |
| 8 | Evaluación de contagio | `lcg.next()` | U(0, 1) | `evaluar_transmision()` |
| 9 | Timer de incubación (E → I) | `lcg.uniform()` | U(2.0, 5.0) | `progresar_estados()` |
| 10 | Timer infeccioso (I → R) | `lcg.uniform()` | U(7.0, 14.0) | `progresar_estados()` |

> Los usos 7 y 8 se repiten en cada día del bucle (hasta 365 veces por réplica), uno por cada infectado activo. Los usos 9 y 10 se repiten por cada nuevo expuesto e infectado generado ese día respectivamente.

### Validación automática del generador

Antes de correr las simulaciones, `episim.py` valida automáticamente la secuencia del LCG con las 6 pruebas estadísticas del módulo `pseudorandom_lib`: medias, varianza, chi-cuadrado, Kolmogorov-Smirnov, póker y rachas. El reporte se imprime en consola con el estadístico obtenido y el criterio de aceptación de cada prueba.

---

## Salidas generadas

Todos los archivos se guardan en `episim/outputs/`:

| Archivo | Descripción |
|---|---|
| `figura1_curvas_epidemicas.png` | Curvas S, E, I, R con banda de confianza al 95% |
| `figura2_comparacion_vacunacion.png` | Infectados activos: escenario con vs. sin vacunación |
| `figura3_distribucion_pico_infectados.png` | Histograma del pico máximo de infectados (I) |
| `figura4_total_infectados.png` | Histograma del total acumulado de infectados |
| `figura5_dia_control.png` | Histograma del día de control de la epidemia |
| `figura6_sensibilidad_tornado.png` | Tornado chart de correlaciones de Spearman por parámetro |
| `tabla1_estadisticas_descriptivas.png` | Tabla comparativa de estadísticas descriptivas por escenario |

---

## Tiempos de ejecución

| Escenario | Tiempo aproximado |
|---|---|
| 1.000 simulaciones con vacunación | ~52 s |
| 1.000 simulaciones sin vacunación | ~91 s |
| **Total** | **~143 s** |

---

## Especificaciones del equipo de desarrollo

| Componente | Especificación |
|---|---|
| Lenguaje | Python 3.13.2 |
| Sistema operativo | Windows |
| Procesador | Intel Core i7-13620H |
| Memoria RAM | 16 GB |
