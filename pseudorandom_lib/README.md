# pseudorandom_lib

Librería de **generación, validación y visualización** de números pseudoaleatorios desarrollada para el curso de *Simulación de computadores* (UPTC).

Incluye:
- Varios **generadores** (congruenciales, cuadrados medios y transformaciones de distribución).
- **Pruebas estadísticas** clásicas para secuencias en **U(0,1)**.
- Un módulo de **gráficas** para el taller.
- Una **interfaz gráfica** (GUI) para ejecutar y ver resultados/plots en pantalla.

---

## Estructura del proyecto

```
pseudorandom_lib/
├── app.py                  # Interfaz gráfica (Tk/ttk)
├── main.py                 # Ejecución por consola: genera y valida (y carga semillas si existen)
├── visualizations.py       # Genera/guarda las 8 gráficas del taller (PNG en graficas/)
├── generators/
│   ├── congruential.py     # Congruencial lineal (LCG) -> [0,1)
│   ├── congruential_ext.py # Congruencial multiplicativo y aditivo -> [0,1)
│   ├── middle_squares.py   # Cuadrados medios (+ versión safe) -> [0,1) hasta degeneración
├── distributions/
│   └── distributions.py    # Transformaciones sobre Ri: uniform_from_ri / normal_from_ri (+ wrappers con seed)
├── validators/
│   ├── means_test.py       # Prueba de medias
│   ├── variance_test.py    # Prueba de varianza
│   ├── chi_square_test.py  # Prueba Chi-cuadrado
│   ├── ks_test.py          # Prueba Kolmogorov–Smirnov
│   ├── poker_test.py       # Prueba de Póker
│   └── runs_test.py        # Prueba de rachas
├── utils/
│   └── seed_loader.py      # Carga/validación de semillas desde .txt/.csv o manual (con reporte)
├── seeds/                  # Archivos con semillas precargadas
└── graficas/               # Salidas PNG del módulo de visualizaciones (ejemplo incluido)
```

---

## Requisitos

- Python 3.8+
- `numpy`, `scipy`
- `matplotlib` (para gráficas y GUI)

GUI (por defecto):
- `tkinter/ttk` (viene con Python en Windows normalmente)

Instalación típica:

```bash
pip install numpy scipy matplotlib
```

---

## Convenciones (tipos y rangos)

- **Secuencias uniformes**: la mayoría de pruebas (`validators/`) asumen números en **[0, 1)** (distribución teórica U(0,1)).
- **Entrada `numbers`** en validadores: acepta `list[float]` o `numpy.ndarray` (cualquier iterable indexable funciona en la práctica).
- **Determinismo**: mismas entradas (semilla/parámetros) ⇒ misma secuencia.
- **Parámetro `g`** (congruenciales): el módulo se define como `m = 2^g`.

> Nota sobre la “Normal”: `distributions/distributions.py` implementa `normal_from_ri(...)`/`normal_transform(...)` como **muestras** `N(μ, σ)` usando una aproximación de la **inversa** de la CDF normal estándar (`Zi = Φ^{-1}(Ri)`). Como son valores en **R** (no en `[0,1)`), no se valida con las 6 pruebas de uniformidad; se grafica aparte.

---

## Generadores incluidos

Todos los generadores están en `pseudorandom_lib/generators/`:

- **Congruencial lineal (LCG)**: `linear_congruential(seed, n, a, c, g)` → `Ri ∈ [0,1)`.
- **Congruencial multiplicativo**: `multiplicative_congruential(seed, n, a, g)` → `Ri ∈ [0,1)` (la semilla no puede ser `0`).
- **Congruencial aditivo (Fibonacci retrasado)**: `additive_congruential(seed, n, k, j, g)` → `Ri ∈ [0,1)`.
- **Cuadrados medios**: `middle_squares(seed, n, digits)` y `middle_squares_safe(...)` (puede degenerar).

Transformaciones de distribución (aplicadas sobre una secuencia base `Ri`):

- **Uniforme U(a,b)**: `uniform_from_ri(ri_list, lower, upper)` (transformación lineal).
- **Normal N(mu, sigma)**: `normal_from_ri(ri_list, mu, sigma)` (inversa aprox. Φ^-1).

Nota: las **pruebas de validación** están pensadas para secuencias en **[0,1)** (uniformidad). En la GUI, los generadores que no produzcan valores en `[0,1)` solo habilitan **histograma**.

---

## Pruebas (validadores) incluidos

En `pseudorandom_lib/validators/`:

- Medias
- Varianza
- Chi-cuadrado
- Kolmogorov–Smirnov
- Póker
- Rachas

Cada validador expone:
- `*_test(numbers, ...)` → retorna un `dict` con métricas y `passed`
- `print_*_test(numbers, ...)` → imprime el reporte en consola

Ejemplo rápido:

```python
from generators.congruential import linear_congruential
from validators.means_test import means_test

nums = linear_congruential(seed=12345, n=10000)
res = means_test(nums, alpha=0.05)
print(res["passed"])
```

---

## Documentación técnica (API)

### Importación (import paths)

Este proyecto **no está empaquetado** como `pip package` (no hay `pseudorandom_lib/__init__.py`). Por eso, las importaciones del tipo:

```python
from generators.congruential import linear_congruential
```

funcionan cuando:
- ejecutas tus scripts **desde** la carpeta `pseudorandom_lib/`, o
- agregas `pseudorandom_lib/` al `sys.path`.

Ejemplo (si tu script está fuera de `pseudorandom_lib/`):

```python
import sys
sys.path.insert(0, r"RUTA\\AL\\PROYECTO\\pseudorandom_lib")
from generators.congruential import linear_congruential
```

---

### `generators/congruential.py`

#### `linear_congruential(seed, n, a=1664525, c=1013904223, g=32)`

Generador congruencial lineal (LCG):

`x_{i+1} = (a·x_i + c) mod m`, con `m = 2^g`, y `R_i = x_i / m`.

- Parámetros
  - `seed` (`int`): semilla inicial (`X0`).
  - `n` (`int`): cantidad de valores a generar.
  - `a` (`int`): multiplicador.
  - `c` (`int`): incremento.
  - `g` (`int`): exponente del módulo `m = 2^g`.
- Retorna: `numpy.ndarray` (`float64`) de longitud `n` con valores en `[0, 1)`.
- Uso:
  ```python
  from generators.congruential import linear_congruential
  nums = linear_congruential(seed=12345, n=10000)
  ```

---

### `generators/congruential_ext.py`

#### `multiplicative_congruential(seed, n, a=69069, g=32)`

Congruencial multiplicativo (caso `c=0`):

`x_{i+1} = (a·x_i) mod (2^g)`; `R_i = x_i / (2^g)`.

- Parámetros
  - `seed` (`int`): semilla inicial (**no puede ser 0**; recomendado impar).
  - `n` (`int`): cantidad de valores.
  - `a` (`int`): multiplicador (por defecto `69069`).
  - `g` (`int`): exponente del módulo.
- Retorna: `list[float]` de longitud `n` en `[0, 1)`.
- Lanza: `ValueError` si `seed == 0`.
- Uso:
  ```python
  from generators.congruential_ext import multiplicative_congruential
  nums = multiplicative_congruential(seed=13579, n=5000)
  ```

#### `additive_congruential(seed, n, k=55, j=24, g=32)`

Congruencial aditivo (Fibonacci retrasado):

`x_n = (x_{n-k} + x_{n-j}) mod (2^g)` con `0 < j < k`.

- Parámetros
  - `seed` (`int`): semilla base para inicializar el historial de tamaño `k` (se inicializa internamente con un LCG).
  - `n` (`int`): cantidad de valores.
  - `k` (`int`): rezago mayor.
  - `j` (`int`): rezago menor (**debe cumplir `0 < j < k`**).
  - `g` (`int`): exponente del módulo.
- Retorna: `list[float]` de longitud `n` en `[0, 1)`.
- Lanza: `ValueError` si no se cumple `0 < j < k`.
- Uso:
  ```python
  from generators.congruential_ext import additive_congruential
  nums = additive_congruential(seed=12345, n=10000, k=55, j=24)
  ```

---

### `generators/middle_squares.py`

#### `middle_squares(seed, n, digits=4)`

Generador por **Cuadrados Medios** (Von Neumann). Eleva al cuadrado, rellena a `2*digits` dígitos y extrae los `digits` centrales.

- Parámetros
  - `seed` (`int`): semilla inicial (idealmente con `digits` dígitos).
  - `n` (`int`): cantidad de valores.
  - `digits` (`int`): cantidad de dígitos a extraer (por defecto `4`).
- Retorna: `list[float]` en `[0, 1)` (normalización por `10^digits`).
- Lanza: `ValueError` si la secuencia **degenera a 0** (estado absorbente) durante la generación.
- Uso:
  ```python
  from generators.middle_squares import middle_squares
  nums = middle_squares(seed=1234, n=200, digits=4)
  ```

#### `middle_squares_safe(seed, n, digits=4)`

Versión “segura” que no aborta: si hay degeneración, devuelve lo generado hasta ese punto.

- Parámetros: mismos que `middle_squares`.
- Retorna: `tuple (numbers, completed, degeneracy_iter)`
  - `numbers` (`list[float]`): puede ser menor a `n` si degeneró.
  - `completed` (`bool`): `True` si generó `n` valores sin degeneración.
  - `degeneracy_iter` (`int`): iteración (1-based) donde degeneró; `-1` si no degeneró.
- Uso:
  ```python
  from generators.middle_squares import middle_squares_safe
  nums, ok, it = middle_squares_safe(seed=1005, n=10000, digits=4)
  ```

### `distributions/distributions.py`

Transformaciones pensadas para aplicarse sobre una secuencia base `Ri` ya generada (la GUI usa estas funciones para “distribuir” los `Ri` del generador seleccionado).

#### `uniform_from_ri(ri_list, lower=0.0, upper=1.0)`

- Entrada: `ri_list` con `Ri` en `[0,1)`.
- Salida: `Ni` en `[lower, upper)`.

#### `normal_from_ri(ri_list, mu=0.0, sigma=1.0)`

- Entrada: `ri_list` con `Ri` en `(0,1)` (se hace clamp por robustez).
- Salida: muestras `Xi ~ N(μ, σ)` usando una aproximación de `Φ^{-1}`.

#### `uniform_transform(seed, n, lower=0.0, upper=1.0, a=1664525, c=1013904223, g=32)`

Wrapper de conveniencia: genera `Ri` con LCG y aplica `uniform_from_ri(...)`.

#### `normal_transform(seed, n, mu=0.0, sigma=1.0, a=1664525, c=1013904223, g=32)`

Wrapper de conveniencia: genera `Ri` con LCG y aplica `normal_from_ri(...)` (inversa aprox. Φ⁻¹).

---

### `validators/means_test.py`

#### `means_test(numbers, alpha=0.05)`

Prueba de medias para `U(0,1)`. Verifica que la media muestral esté dentro del intervalo de confianza.

- Parámetros
  - `numbers` (`list[float] | np.ndarray`): secuencia en `[0,1)`.
  - `alpha` (`float`): nivel de significancia.
- Retorna: `dict` con claves `mean`, `lower_bound`, `upper_bound`, `z_value`, `passed`.
- Uso:
  ```python
  from validators.means_test import means_test
  res = means_test(nums, alpha=0.05)
  ```

#### `print_means_test(numbers, alpha=0.05)`

Imprime en consola el reporte (llama internamente a `means_test`).

---

### `validators/variance_test.py`

#### `variance_test(numbers, alpha=0.05)`

Prueba de varianza para `U(0,1)` usando cuantiles de Chi-cuadrado con `df = n-1`.

- Parámetros: `numbers`, `alpha`.
- Retorna: `dict` con claves `variance`, `lower_bound`, `upper_bound`, `chi2_lower`, `chi2_upper`, `passed`.
- Uso:
  ```python
  from validators.variance_test import variance_test
  res = variance_test(nums, alpha=0.05)
  ```

#### `print_variance_test(numbers, alpha=0.05)`

Imprime en consola el reporte (llama internamente a `variance_test`).

---

### `validators/chi_square_test.py`

#### `_sturges(n)` *(auxiliar interno)*

Calcula el número de intervalos `k` con la regla de Sturges (mínimo 5).

#### `chi_square_test(numbers, k=None, alpha=0.05)`

Prueba Chi-cuadrado de uniformidad sobre `k` intervalos en `[0,1)`.

- Parámetros
  - `numbers`: secuencia en `[0,1)`.
  - `k` (`int | None`): número de intervalos. Si es `None`, usa Sturges.
  - `alpha` (`float`): significancia.
- Retorna: `dict` con `chi2_calculated`, `chi2_critical`, `degrees_freedom`, `observed_freq`, `expected_freq`, `intervals`, `k`, `passed`.
- Notas: si `n/k < 5`, la función imprime una advertencia (frecuencia esperada baja).
- Uso:
  ```python
  from validators.chi_square_test import chi_square_test
  res = chi_square_test(nums, alpha=0.05)
  ```

#### `print_chi_square_test(numbers, k=None, alpha=0.05)`

Imprime el reporte en consola (incluye el intervalo con mayor desviación).

---

### `validators/ks_test.py`

#### `_sturges(n)` *(auxiliar interno)*

Calcula `k` con Sturges (mínimo 5).

#### `ks_test(numbers, k=None, alpha=0.05)`

Prueba Kolmogorov–Smirnov sobre frecuencias acumuladas por intervalos.

- Parámetros: `numbers`, `k` (si `None` usa Sturges), `alpha`.
- Retorna: `dict` con `dmax`, `dmax_critical`, `intervals`, `observed_freq`, `observed_cumul`, `expected_cumul`, `prop_observed`, `prop_expected`, `differences`, `k`, `passed`.
- Nota técnica: el valor crítico usa la aproximación `const / sqrt(n)` y solo distingue `alpha` en `{0.10, 0.05, 0.01}` (otros valores caen en el caso por defecto `0.05`).
- Uso:
  ```python
  from validators.ks_test import ks_test
  res = ks_test(nums, alpha=0.05)
  ```

#### `print_ks_test(numbers, k=None, alpha=0.05)`

Imprime en consola el reporte (incluye el intervalo donde ocurre `DMAX`).

---

### `validators/poker_test.py`

#### Constantes

- `POKER_NAMES` (`dict[str, str]`): nombres legibles de las categorías.
- `POKER_PROBS` (`dict[str, float]`): probabilidades teóricas por categoría.

#### `_get_five_digits(number)` *(auxiliar interno)*

Extrae los 5 primeros dígitos decimales (truncando): `int(number * 100000)`.

#### `_classify_hand(digits)` *(auxiliar interno)*

Clasifica una “mano” de 5 dígitos en una categoría: `"D", "O", "T", "K", "F", "P", "Q"`.

#### `poker_test(numbers, alpha=0.05)`

Prueba de póker: compara frecuencias observadas vs esperadas por categoría usando Chi-cuadrado.

- Parámetros: `numbers` en `[0,1)`, `alpha`.
- Retorna: `dict` con `chi2_calculated`, `chi2_critical`, `degrees_freedom`, `observed`, `expected`, `passed`.
- Uso:
  ```python
  from validators.poker_test import poker_test
  res = poker_test(nums, alpha=0.05)
  ```

#### `print_poker_test(numbers, alpha=0.05)`

Imprime el reporte en consola (tabla Oi/Ei y contribuciones).

---

### `validators/runs_test.py`

#### `runs_test(numbers, alpha=0.05)`

Prueba de rachas (independencia) con clasificación `+` si `r >= 0.5` y `-` si `r < 0.5`.

- Parámetros: `numbers` en `[0,1)`, `alpha`.
- Retorna: `dict` con `z_calculated`, `z_critical`, `total_runs`, `n_plus`, `n_minus`, `mu_r`, `var_r`, `signs`, `passed`.
- Uso:
  ```python
  from validators.runs_test import runs_test
  res = runs_test(nums, alpha=0.05)
  ```

#### `print_runs_test(numbers, alpha=0.05)`

Imprime el reporte en consola (muestra preview de signos).

---

### `utils/seed_loader.py`

#### `_validate_seed(value)` *(auxiliar interno)*

Convierte `value` a `int` no-negativo.

- Retorna: `(seed_int, None)` si es válido; `(None, "mensaje")` si no lo es.

#### `_process_raw_values(raw_values, remove_duplicates=False)` *(auxiliar interno)*

Valida una lista de valores crudos y arma un reporte.

- Parámetros
  - `raw_values` (`list[Any]`): strings o números.
  - `remove_duplicates` (`bool`): elimina duplicados preservando orden.
- Retorna: `dict` con `seeds`, `errors`, `total`, `valid`, `invalid`.

#### `load_seeds_txt(filepath, remove_duplicates=False)`

Carga semillas desde `.txt` soportando separadores por línea, coma, `;` o espacios (ignora comentarios `#`).

- Retorna: `dict` como `_process_raw_values` + `filepath`.
- Lanza: `FileNotFoundError` si no existe; `ValueError` si no es `.txt`.

#### `load_seeds_csv(filepath, column=None, remove_duplicates=False)`

Carga semillas desde `.csv` leyendo una columna.

- Selección de columna (`column_used`):
  1) si `column` se especifica, usa esa columna;
  2) si no, busca `seed` o `semilla` (case-insensitive);
  3) si no existe, usa la primera columna.
- Retorna: `dict` como `_process_raw_values` + `filepath` y `column_used`.
- Lanza: `FileNotFoundError` o `ValueError` (extensión o columna inválida / CSV sin cabecera).

#### `load_seeds_manual(remove_duplicates=False)`

Ingreso por consola. Termina con `fin`, `q`, `exit`, `salir` o línea vacía.

#### `load_seeds(source, column=None, remove_duplicates=False)`

Función unificada:

- `source="manual"` ⇒ `load_seeds_manual(...)`
- `source="*.txt"` ⇒ `load_seeds_txt(...)`
- `source="*.csv"` ⇒ `load_seeds_csv(..., column=column)`

#### `print_load_report(result)`

Imprime un resumen del resultado de carga (incluye preview de semillas y lista de errores).

---

### `visualizations.py`

Este módulo genera y guarda gráficas del taller en `pseudorandom_lib/graficas/` usando `matplotlib` (backend `Agg`).

#### `_guardar(fig, nombre)` *(auxiliar interno)*

Guarda la figura en `graficas/<nombre>` (PNG) y cierra el figure.

#### `_estado(paso)` *(auxiliar interno)*

Devuelve `(texto, color)` según si una prueba “cumple”.

#### `grafica_histogramas(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números.
- Retorna: `None` (guarda y cierra la figura).
- Efecto: guarda `01_histogramas.png`.

#### `grafica_medias(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `02_prueba_medias.png`.

#### `grafica_varianza(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `03_prueba_varianza.png`.

#### `grafica_chi_cuadrado(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `04_prueba_chi_cuadrado.png`.

#### `grafica_ks(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `05_prueba_ks.png`.

#### `grafica_poker(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `06_prueba_poker.png`.

#### `grafica_rachas(generadores)`

- Parámetros: `generadores` (`dict[str, Sequence[float]]`): nombre → números (validables en `[0,1)`).
- Retorna: `None`.
- Efecto: guarda `07_prueba_rachas.png`.

#### `grafica_normal(nums_norm, nums_base)`

Gráfica específica adicional para el generador Normal (muestras `Xi`).

- Parámetros
  - `nums_norm`: lista/array con muestras `Xi ~ N(μ, σ)`.
  - `nums_base`: no se usa en la visualización actual (se mantiene por compatibilidad con llamadas previas).
- Retorna: `None`.
- Efecto: guarda `08_generador_normal.png`.

---

### `main.py` (consola)

Script integrador por consola (genera secuencias, corre pruebas e imprime reportes).

#### `separador(titulo)`

Imprime un separador con título en consola.

#### `correr_pruebas(numeros, alpha=ALPHA)`

Ejecuta las 6 pruebas (`means_test`, `variance_test`, `chi_square_test`, `ks_test`, `poker_test`, `runs_test`) y devuelve un `dict` con resultados booleanos (`passed`).

#### `imprimir_resumen(nombre_generador, resultados)`

Imprime un resumen `x/6` de pruebas aprobadas por generador.

---

### `app.py` (GUI)

Interfaz gráfica con Tk/ttk que usa los generadores/validadores y crea figuras `matplotlib` embebidas.

#### `generar_numeros(semilla, n=N, params=None, generador_sel="Todos")`

Genera números para todos los métodos y devuelve también el estado de degeneración de Cuadrados Medios.

- Parámetros
  - `semilla` (`int`): semilla del usuario.
  - `n` (`int`): cantidad de números (default global `N=10000`).
  - `params` (`dict | None`): sobreescrituras de parámetros **solo** si `generador_sel != "Todos"`.
  - `generador_sel` (`str`): `"Todos"` o el nombre exacto de un generador (según la GUI).
- Retorna: `(generadores, completo_cm, iter_deg)`
  - `generadores` (`dict[str, Sequence[float] | None]`): incluye `"Cuadrados Medios": None` si se generan menos de 50 valores.
  - `completo_cm` (`bool`): `True` si Cuadrados Medios no degeneró.
  - `iter_deg` (`int`): iteración de degeneración, o `-1` si no degeneró.

#### `validar(nums)`

Corre todas las pruebas (por defecto) y devuelve un `dict` con resultados por prueba (incluye los dicts de cada validador).

#### `validar_seleccion(nums, pruebas=None)`

Corre un subconjunto de pruebas (según selección en la GUI).

- Parámetros
  - `nums`: secuencia en `[0,1)`.
  - `pruebas` (`list[str] | None`): nombres de pruebas. Si es `None`, ejecuta todas.
- Retorna: `dict` `nombre_prueba -> dict` (incluye `passed`).

#### `_short_gen_name(nombre)` *(auxiliar interno)*

Acorta nombres para etiquetas de ejes.

#### `_tight_layout_with_title(fig, top=0.92, bottom=0.08, left=0.0, right=1.0)` *(auxiliar interno)*

Aplica `tight_layout` reservando margen para el título.

#### Figuras para la GUI

Estas funciones **no guardan** archivos por defecto: retornan un `matplotlib.figure.Figure` para mostrarse en la interfaz.

- `fig_histogramas(generadores, params_por_gen=None)`
  - `generadores`: `dict[str, Sequence[float] | None]` (p. ej. salida de `generar_numeros`).
- `fig_prueba_medias(resultados_por_gen)` / `fig_prueba_varianza(resultados_por_gen)`
  - `resultados_por_gen`: `dict[str, dict]` donde cada valor es el dict retornado por `validar(...)`.
- `fig_prueba_chi(resultados_por_gen)` / `fig_prueba_ks(resultados_por_gen)` / `fig_prueba_poker(resultados_por_gen)` / `fig_prueba_rachas(resultados_por_gen)`
  - Mismo contrato de `resultados_por_gen` (contiene los dicts de cada prueba).

#### `class App`

Clase principal de la GUI (construye ventanas, controles, ejecución en hilo y render de figuras).

---

## Uso por consola

### 1) Ejecutar la validación completa (consola)

Desde `pseudorandom_lib/`:

```bash
python main.py
```

`main.py`:
- Usa `SEED`, `N` y `ALPHA` definidos al inicio del archivo.
- Si existen `seeds/semillas.csv` o `seeds/semillas.txt`, intenta cargar semillas con `utils/seed_loader.py` y usa la primera semilla válida.

### 2) Generar las gráficas del taller (PNG)

Desde `pseudorandom_lib/`:

```bash
python visualizations.py
```

Esto genera y guarda (por defecto) **8 gráficas** en `pseudorandom_lib/graficas/`:
1. Histogramas por generador
2. Prueba de medias
3. Prueba de varianza
4. Chi-cuadrado (Fo vs Fe)
5. K–S (FEC observada vs teórica)
6. Póker (Oi vs Ei)
7. Rachas
8. Visualización para la Normal (según el enfoque del taller)

---

## Interfaz gráfica (GUI)

### Ejecutar

Desde `pseudorandom_lib/`:

```bash
python app.py
```

La interfaz usa **tkinter/ttk por defecto**.

### Cómo usarla (paso a paso)

1) **Cargar o escribir semilla**
   - Escribe una semilla en el campo **Semilla** y pulsa **Usar**, o
   - Abre un archivo **.txt** / **.csv** y selecciona una semilla del desplegable.

2) **Elegir generador**
   - `Todos`: ejecuta todos los generadores (cada uno con sus defaults).
   - O selecciona un generador específico para correr solo ese.

3) **Editar parámetros (opcional)**
   - Al elegir un generador, aparece un panel con parámetros editables (por ejemplo `a,c,g` en congruenciales; `k/j/g` en aditivo).

4) **Seleccionar distribución (opcional)**
   - Puedes aplicar una transformación de distribución a los `Ri` generados:
     - `Uniforme U(a,b)` y/o `Normal N(μ,σ)`.
   - La pestaña **Distribuciones** muestra los histogramas resultantes (solo gráficas; no se aplican las 6 pruebas de uniformidad).

5) **Seleccionar pruebas de validación**
   - Marca qué pruebas quieres ejecutar (Medias, Varianza, Chi-cuadrado, K-S, Poker, Rachas).
   - Puedes usar **Todas** / **Ninguna** para marcar rápido.

6) **Definir N**
   - En **N (números a generar)** (mínimo `100`).

7) **Generar y validar**
   - Pulsa **Generar y Validar**.
   - La pestaña **Resultados** muestra ✓/✗ en las pruebas seleccionadas y un total `x/k` (k = # de pruebas marcadas). Las no seleccionadas aparecen como `—`.

8) **Ver/guardar gráficas**
   - En **Gráfica a mostrar**, selecciona: Histogramas, Medias, Varianza, Chi-cuadrado, K-S, Poker o Rachas (se deshabilitan automáticamente si no marcaste la prueba).
   - En la pestaña **Distribuciones**, se muestran histogramas de las transformaciones aplicadas sobre los `Ri`.
   - Usa **Guardar gráfica (PNG)** para exportar la figura de la pestaña activa (también permite PDF).

Nota: la GUI **solo valida** (aplica las pruebas seleccionadas) a generadores cuyos valores estén en **[0,1)**. Para otros casos, la app deja disponible únicamente **Histogramas**.

---

## Semillas: formatos soportados

La función `utils.seed_loader.load_seeds(...)` soporta:

- `.txt`: una semilla por línea o separadas por comas/espacios/punto y coma (se ignoran líneas que empiezan con `#`).
- `.csv`: columna `seed` o `semilla` (si no existe, toma la primera columna).


## Estado actual (implementado)

| Componente | Estado |
|---|---|
| Congruencial lineal | ✅ |
| Congruencial multiplicativo | ✅ |
| Congruencial aditivo | ✅ |
| Cuadrados medios (safe) | ✅ |
| Transformación uniforme U(a,b) | ✅ |
| Transformación normal N(mu,sigma) | ✅ |
| Pruebas: medias/varianza/chi²/K–S/póker/rachas | ✅ |
| Carga de semillas (.txt/.csv/manual) | ✅ |
| Interfaz gráfica | ✅ |
