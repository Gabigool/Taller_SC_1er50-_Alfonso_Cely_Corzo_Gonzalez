"""
EpiSim - Simulacion Montecarlo de propagacion de enfermedades contagiosas
Modelo SEIR modificado con parametros estocasticos

Integra el modulo pseudorandom_lib (Punto 3) para toda generacion de
numeros pseudoaleatorios. Se utiliza directamente la funcion
linear_congruential() de generators/congruential.py — sin reimplementar
ni envolver la logica del generador en este modulo.

Al inicio de cada replica se genera un bloque de N_RNG numeros con
linear_congruential(seed, N_RNG) y se consume secuencialmente mediante
un indice interno. Esto garantiza:
    - Uso directo y verificable del modulo pseudorandom_lib (Punto 3)
    - Reproducibilidad total por semilla
    - Trazabilidad: cada numero tiene un indice fijo en la secuencia

VALIDACION: antes de correr cualquier simulacion se valida la secuencia
del generador con las seis pruebas estadisticas del Punto 3
(medias, varianza, chi-cuadrado, KS, poker, rachas).

ARQUITECTURA MODULAR:
    - generar_contactos()   : Paso 1 del enunciado
    - evaluar_transmision() : Pasos 2 y 3 del enunciado
    - progresar_estados()   : Transiciones E->I e I->R
    - simular_seir()        : orquesta las tres funciones anteriores

PARAMETRIZACION EXTERNA:
    cargar_parametros(ruta) lee parametros desde .csv o .txt en formato
    PARAMETRO,VALOR. Si no se llama, se usan los valores por defecto.

Autores: Gabriel Santiago Cely Forero, Alec Fabian Corzo Salazar,
        Karina Lucero Alfonso Valderrama, Anthony Alejandro Gonzalez Sanchez
Universidad Pedagogica y Tecnologica de Colombia - 2026
"""

import sys
import os
import time
import math
from pathlib import Path

# ── Ruta al modulo pseudorandom_lib (Punto 3) ─────────────────────────────
try:
    _EPISIM_DIR = Path(__file__).resolve().parent
except NameError:
    _EPISIM_DIR = Path.cwd().resolve()

_PSEUDORANDOM_LIB_DIR = (_EPISIM_DIR.parent / "pseudorandom_lib").resolve()
if _PSEUDORANDOM_LIB_DIR.is_dir() and str(_PSEUDORANDOM_LIB_DIR) not in sys.path:
    sys.path.insert(0, str(_PSEUDORANDOM_LIB_DIR))

# Importar directamente desde pseudorandom_lib (Punto 3)
# — generador y los seis validadores estadisticos —
from generators.congruential    import linear_congruential
from validators.means_test      import means_test
from validators.variance_test   import variance_test
from validators.chi_square_test import chi_square_test
from validators.ks_test         import ks_test
from validators.poker_test      import poker_test
from validators.runs_test       import runs_test


# ─────────────────────────────────────────────────────────────────────────
# PARAMETROS POR DEFECTO
# ─────────────────────────────────────────────────────────────────────────
N_POBLACION      = 10_000
INFECTADOS_INIT  = 10
DIAS             = 365
N_SIMULACIONES   = 1_000
BASE_SEED        = 42
ALPHA            = 0.05

# Tamano del bloque de numeros pseudoaleatorios por replica.
# Se sobreestima para garantizar que no se agote durante los 365 dias.
# En el peor caso: 6 params + 365 dias x (I_max contactos x 2 + nuevos_exp + nuevos_inf)
# Con N=10000 e I_max~5000: 6 + 365*(5000*2 + 5000 + 5000) = ~5.5M — se usa 6M por margen.
N_RNG = 500000

BETA_MAX_FORMULA = 10
BETA_MIN         = 3.0
BETA_MAX_PARAM   = 5.0
INC_MIN          = 2.0
INC_MAX          = 5.0
INF_MIN          = 7.0
INF_MAX          = 14.0
P_MIN            = 0.4
P_MAX            = 0.6
VAC_MIN          = 0.3
VAC_MAX          = 0.7
EFECT_MIN        = 0.80
EFECT_MAX        = 0.95


# ─────────────────────────────────────────────────────────────────────────
# FUNCIONES AUXILIARES PARA CONSUMO SECUENCIAL DEL BLOQUE LCG
# ─────────────────────────────────────────────────────────────────────────
def _next(rng: list, idx: list) -> float:
    """
    Devuelve el siguiente numero del bloque pseudoaleatorio y avanza el indice.

    Parametros:
        rng : lista generada por linear_congruential() — numeros en [0, 1)
        idx : lista de un elemento que actua como puntero mutable [indice_actual]

    Retorna:
        float en [0, 1)
    """
    val = rng[idx[0]]
    idx[0] += 1
    return val


def _uniform(rng: list, idx: list, lo: float, hi: float) -> float:
    """
    Escala el siguiente numero del bloque al rango [lo, hi).

    Parametros:
        rng : bloque de numeros pseudoaleatorios
        idx : puntero mutable [indice_actual]
        lo  : limite inferior del rango
        hi  : limite superior del rango

    Retorna:
        float en [lo, hi)
    """
    return lo + (hi - lo) * _next(rng, idx)


# ─────────────────────────────────────────────────────────────────────────
# PARAMETRIZACION EXTERNA DESDE ARCHIVO
# ─────────────────────────────────────────────────────────────────────────
def cargar_parametros(ruta: str) -> dict:
    """
    Carga los parametros de simulacion desde un archivo externo .csv o .txt
    en formato PARAMETRO,VALOR (una entrada por linea).

    Las lineas que comienzan con '#' se tratan como comentarios y se ignoran.
    Las lineas en blanco tambien se ignoran.

    Parametros reconocidos:
        N_POBLACION, INFECTADOS_INIT, DIAS, N_SIMULACIONES, BASE_SEED,
        BETA_MAX_FORMULA, BETA_MIN, BETA_MAX_PARAM,
        INC_MIN, INC_MAX, INF_MIN, INF_MAX,
        P_MIN, P_MAX, VAC_MIN, VAC_MAX, EFECT_MIN, EFECT_MAX

    Retorna:
        dict con los parametros cargados.
    """
    global N_POBLACION, INFECTADOS_INIT, DIAS, N_SIMULACIONES, BASE_SEED
    global BETA_MAX_FORMULA, BETA_MIN, BETA_MAX_PARAM
    global INC_MIN, INC_MAX, INF_MIN, INF_MAX
    global P_MIN, P_MAX, VAC_MIN, VAC_MAX, EFECT_MIN, EFECT_MAX

    MAPA = {
        "N_POBLACION"     : ("N_POBLACION",      int),
        "INFECTADOS_INIT" : ("INFECTADOS_INIT",   int),
        "DIAS"            : ("DIAS",              int),
        "N_SIMULACIONES"  : ("N_SIMULACIONES",    int),
        "BASE_SEED"       : ("BASE_SEED",         int),
        "BETA_MAX_FORMULA": ("BETA_MAX_FORMULA",  int),
        "BETA_MIN"        : ("BETA_MIN",          float),
        "BETA_MAX_PARAM"  : ("BETA_MAX_PARAM",    float),
        "INC_MIN"         : ("INC_MIN",           float),
        "INC_MAX"         : ("INC_MAX",           float),
        "INF_MIN"         : ("INF_MIN",           float),
        "INF_MAX"         : ("INF_MAX",           float),
        "P_MIN"           : ("P_MIN",             float),
        "P_MAX"           : ("P_MAX",             float),
        "VAC_MIN"         : ("VAC_MIN",           float),
        "VAC_MAX"         : ("VAC_MAX",           float),
        "EFECT_MIN"       : ("EFECT_MIN",         float),
        "EFECT_MAX"       : ("EFECT_MAX",         float),
    }

    ruta_path = Path(ruta)
    if not ruta_path.exists():
        raise FileNotFoundError(f"Archivo de parametros no encontrado: {ruta}")

    cargados = {}
    errores  = []

    with open(ruta_path, "r", encoding="utf-8") as f:
        for nlinea, linea in enumerate(f, 1):
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            partes = linea.split(",")
            if len(partes) < 2:
                errores.append(f"  Linea {nlinea} ignorada: '{linea}'")
                continue
            clave = partes[0].strip().upper()
            valor = partes[1].strip()
            if clave not in MAPA:
                continue
            nombre_var, tipo = MAPA[clave]
            try:
                globals()[nombre_var] = tipo(valor)
                cargados[clave] = tipo(valor)
            except ValueError:
                errores.append(f"  Linea {nlinea}: valor invalido para '{clave}'")

    print(f"\n[Parametros cargados desde: {ruta_path.name}]")
    for k, v in cargados.items():
        print(f"  {k:<20} = {v}")
    if errores:
        for e in errores:
            print(e)

    return cargados


# ─────────────────────────────────────────────────────────────────────────
# VALIDACION DEL GENERADOR (pruebas del Punto 3)
# ─────────────────────────────────────────────────────────────────────────
def validar_generador(seed: int = None, n: int = 10_000,
                      alpha: float = None, verbose: bool = True) -> bool:
    """
    Valida la secuencia producida por linear_congruential() con las seis
    pruebas estadisticas del modulo pseudorandom_lib (Punto 3).

    Parametros:
        seed    : semilla a validar (por defecto BASE_SEED)
        n       : cantidad de numeros a generar para la prueba
        alpha   : nivel de significancia (por defecto ALPHA)
        verbose : si True imprime el resumen en consola

    Retorna:
        True si aprueba las 6 pruebas, False si alguna falla.
    """
    if seed  is None: seed  = BASE_SEED
    if alpha is None: alpha = ALPHA

    # Generacion directa con el modulo del Punto 3
    numeros = linear_congruential(seed=seed, n=n)

    r_means = means_test(numeros, alpha)
    r_var   = variance_test(numeros, alpha)
    r_chi   = chi_square_test(numeros, alpha=alpha)
    r_ks    = ks_test(numeros, alpha=alpha)
    r_poker = poker_test(numeros, alpha)
    r_runs  = runs_test(numeros, alpha)

    resultados = {
        "Medias"            : r_means["passed"],
        "Varianza"          : r_var["passed"],
        "Chi-cuadrado"      : r_chi["passed"],
        "Kolmogorov-Smirnov": r_ks["passed"],
        "Poker"             : r_poker["passed"],
        "Rachas"            : r_runs["passed"],
    }

    aprobadas = sum(resultados.values())
    todas_ok  = (aprobadas == 6)

    if verbose:
        print(f"\n[Validacion del generador LCG — {n:,} numeros]\n")
        print(f"  Semilla: {seed}  |  alpha={alpha}")
        print(f"  {'Prueba':<22} {'Resultado obtenido':<28} {'Criterio':<28} Estado")
        print("  " + "-" * 90)
        filas = [
            ("Medias",             f"R = {r_means['mean']:.6f}",
             f"[{r_means['lower_bound']:.4f}, {r_means['upper_bound']:.4f}]",  r_means["passed"]),
            ("Varianza",           f"S2 = {r_var['variance']:.6f}",
             f"[{r_var['lower_bound']:.4f}, {r_var['upper_bound']:.4f}]",      r_var["passed"]),
            ("Chi-cuadrado",       f"X2 = {r_chi['chi2_calculated']:.4f} (k={r_chi['k']})",
             f"X2 < {r_chi['chi2_critical']:.4f}",                             r_chi["passed"]),
            ("Kolmogorov-Smirnov", f"D = {r_ks['dmax']:.6f} (k={r_ks['k']})",
             f"D < {r_ks['dmax_critical']:.6f}",                               r_ks["passed"]),
            ("Poker",              f"X2 = {r_poker['chi2_calculated']:.4f}",
             f"X2 < {r_poker['chi2_critical']:.4f}",                           r_poker["passed"]),
            ("Rachas",             f"Z = {r_runs['z_calculated']:.4f}",
             f"|Z| < {r_runs['z_critical']:.4f}",                              r_runs["passed"]),
        ]
        for prueba, obtenido, criterio, paso in filas:
            print(f"  {prueba:<22} {obtenido:<28} {criterio:<28} {'CUMPLE' if paso else 'NO CUMPLE'}")
        print("  " + "-" * 90)
        print(f"  Pruebas aprobadas : {aprobadas} / 6")
        if todas_ok:
            print("  RESULTADO: generador VALIDO para la simulacion.")
        else:
            print("  ADVERTENCIA: el generador no supera todas las pruebas.")

    return todas_ok


# ─────────────────────────────────────────────────────────────────────────
# MODULO 1 — GENERACION DE CONTACTOS
# ─────────────────────────────────────────────────────────────────────────
def generar_contactos(I: int, beta_max: int, rng: list, idx: list) -> int:
    """
    Paso 1 del enunciado: para cada uno de los I infectados activos,
    genera el numero de contactos del dia usando numeros del bloque LCG.

        contactos_i = piso(r * beta_max),   r tomado de rng[idx]

    Parametros:
        I        : infectados activos ese dia
        beta_max : maximo de contactos diarios posibles
        rng      : bloque de numeros generado por linear_congruential()
        idx      : puntero mutable [indice_actual] sobre rng

    Retorna:
        total_contactos (int)
    """
    total = 0
    for _ in range(I):
        r = _next(rng, idx)
        total += int(r * beta_max)
    return total


# ─────────────────────────────────────────────────────────────────────────
# MODULO 2 — EVALUACION DE TRANSMISION
# ─────────────────────────────────────────────────────────────────────────
def evaluar_transmision(S: int, total_contactos: int,
                        p_efectiva: float, rng: list, idx: list) -> tuple:
    """
    Pasos 2 y 3 del enunciado: para cada contacto, selecciona un susceptible
    y evalua si hay contagio usando numeros del bloque LCG.

        Paso 2: seleccionar susceptible (condicionado a S > 0)
        Paso 3: si r < p_efectiva -> contagio (susceptible pasa a E)

    Parametros:
        S               : susceptibles disponibles
        total_contactos : contactos a evaluar (de generar_contactos)
        p_efectiva      : probabilidad efectiva de transmision
        rng             : bloque LCG
        idx             : puntero mutable

    Retorna:
        (nuevos_expuestos, S_actualizado)
    """
    nuevos_expuestos = 0
    for _ in range(total_contactos):
        if S <= 0:
            break
        r = _next(rng, idx)
        if r < p_efectiva:
            nuevos_expuestos += 1
            S -= 1
    return nuevos_expuestos, S


# ─────────────────────────────────────────────────────────────────────────
# MODULO 3 — PROGRESION DE ESTADOS
# ─────────────────────────────────────────────────────────────────────────
def progresar_estados(nuevos_expuestos: int,
                      expuestos_timer: list,
                      infectados_timer: list,
                      rng: list, idx: list) -> tuple:
    """
    Gestiona las transiciones E->I e I->R usando numeros del bloque LCG.

    Para cada nuevo expuesto asigna timer de incubacion ~ U(INC_MIN, INC_MAX).
    Para cada nuevo infectado asigna timer infeccioso ~ U(INF_MIN, INF_MAX).
    Decrementa todos los timers y contabiliza los que llegan a 0.

    Parametros:
        nuevos_expuestos : susceptibles que pasaron a E hoy
        expuestos_timer  : timers activos de individuos en E
        infectados_timer : timers activos de individuos en I
        rng              : bloque LCG
        idx              : puntero mutable

    Retorna:
        (nuevos_infectados, nuevos_recuperados,
         expuestos_timer_sig, infectados_timer_sig)
    """
    # Asignar timers de incubacion a nuevos expuestos
    for _ in range(nuevos_expuestos):
        t = max(1, int(_uniform(rng, idx, INC_MIN, INC_MAX) + 0.5))
        expuestos_timer.append(t)

    # Decrementar E y detectar quienes pasan a I
    nuevos_infectados   = 0
    expuestos_timer_sig = []
    for t in expuestos_timer:
        t -= 1
        if t <= 0:
            nuevos_infectados += 1
        else:
            expuestos_timer_sig.append(t)

    # Asignar timers infecciosos a nuevos infectados
    for _ in range(nuevos_infectados):
        t = max(1, int(_uniform(rng, idx, INF_MIN, INF_MAX) + 0.5))
        infectados_timer.append(t)

    # Decrementar I y detectar quienes se recuperan
    nuevos_recuperados   = 0
    infectados_timer_sig = []
    for t in infectados_timer:
        t -= 1
        if t <= 0:
            nuevos_recuperados += 1
        else:
            infectados_timer_sig.append(t)

    return (nuevos_infectados, nuevos_recuperados,
            expuestos_timer_sig, infectados_timer_sig)


# ─────────────────────────────────────────────────────────────────────────
# SIMULACION DE UNA REPLICA SEIR
# ─────────────────────────────────────────────────────────────────────────
def simular_seir(seed: int, vacunacion: bool = True) -> dict:
    """
    Orquesta las tres funciones modulares para ejecutar una replica
    completa del modelo SEIR estocastico (DIAS dias).

    Toda la aleatoriedad proviene de un bloque generado al inicio con
    linear_congruential(seed, N_RNG) del modulo pseudorandom_lib.
    Los numeros se consumen secuencialmente via _next() / _uniform().

    Flujo por dia:
        1. generar_contactos()   -> total de contactos del dia
        2. evaluar_transmision() -> nuevos expuestos y S actualizado
        3. progresar_estados()   -> transiciones E->I e I->R

    Parametros:
        seed      : semilla para esta replica (BASE_SEED * 1000 + k)
        vacunacion: True activa el escenario con vacunacion

    Retorna:
        dict con series temporales S/E/I/R y metricas de resumen.
    """
    # ── Generacion del bloque de numeros pseudoaleatorios (Punto 3) ──────
    # Se genera UN SOLO bloque al inicio de la replica y se consume
    # secuencialmente. Esto es equivalente a llamar al generador una vez
    # por numero, pero mas eficiente y completamente trazable.
    rng = linear_congruential(seed=seed, n=N_RNG)
    idx = [0]   # puntero mutable: idx[0] = proximo numero a consumir

    # ── Parametros estocasticos del escenario ────────────────────────────
    beta     = _uniform(rng, idx, BETA_MIN,  BETA_MAX_PARAM)  # contactos/dia
    inc_dias = _uniform(rng, idx, INC_MIN,   INC_MAX)         # dias incubacion
    inf_dias = _uniform(rng, idx, INF_MIN,   INF_MAX)         # dias infeccioso
    p_base   = _uniform(rng, idx, P_MIN,     P_MAX)           # prob. transmision

    if vacunacion:
        tasa_vac    = _uniform(rng, idx, VAC_MIN,   VAC_MAX)   # cobertura
        efect_vac   = _uniform(rng, idx, EFECT_MIN, EFECT_MAX) # efectividad
        n_vacunados = int(N_POBLACION * tasa_vac * efect_vac)
    else:
        tasa_vac = efect_vac = 0
        n_vacunados = 0

    # ── Estado inicial ────────────────────────────────────────────────────
    S = max(0, N_POBLACION - INFECTADOS_INIT - n_vacunados)
    E = 0
    I = INFECTADOS_INIT
    R = n_vacunados   # vacunados arrancan en R

    expuestos_timer  = []
    infectados_timer = [max(1, int(inf_dias + 0.5))] * I

    # p_efectiva = p_base x factor_vacunacion  [segun enunciado, Paso 3]
    factor_vacunacion = (1.0 - tasa_vac * efect_vac) if vacunacion else 1.0
    p_efectiva        = p_base * factor_vacunacion

    # ── Series temporales ─────────────────────────────────────────────────
    serie_S = [S]; serie_E = [E]; serie_I = [I]; serie_R = [R]

    pico_I      = I
    dia_pico    = 0
    dia_control = DIAS

    # ── Bucle principal: un dia por iteracion ─────────────────────────────
    for dia in range(1, DIAS + 1):

        if I == 0 and E == 0:
            for _ in range(dia, DIAS + 1):
                serie_S.append(S); serie_E.append(0)
                serie_I.append(0); serie_R.append(R)
            if dia_control == DIAS:
                dia_control = dia
            break

        # Modulo 1
        total_contactos = generar_contactos(I, BETA_MAX_FORMULA, rng, idx)

        # Modulo 2
        nuevos_expuestos, S = evaluar_transmision(
            S, total_contactos, p_efectiva, rng, idx
        )

        # Modulo 3
        (nuevos_infectados, nuevos_recuperados,
         expuestos_timer, infectados_timer) = progresar_estados(
            nuevos_expuestos, expuestos_timer, infectados_timer, rng, idx
        )

        E = max(0, E + nuevos_expuestos  - nuevos_infectados)
        I = max(0, I + nuevos_infectados - nuevos_recuperados)
        R = R + nuevos_recuperados

        serie_S.append(S); serie_E.append(E)
        serie_I.append(I); serie_R.append(R)

        if I > pico_I:
            pico_I   = I
            dia_pico = dia

        if I < int(0.01 * N_POBLACION) and dia_control == DIAS and dia > 30:
            dia_control = dia

    return {
        "S": serie_S, "E": serie_E, "I": serie_I, "R": serie_R,
        "pico_I"          : pico_I,
        "dia_pico"        : dia_pico,
        "total_infectados": N_POBLACION - serie_S[-1],
        "dia_control"     : dia_control,
        "beta"            : beta,
        "p_base"          : p_base,
        "inc_dias"        : inc_dias,
        "inf_dias"        : inf_dias,
        "n_vacunados"     : n_vacunados,
    }


# ─────────────────────────────────────────────────────────────────────────
# EJECUTAR N SIMULACIONES
# ─────────────────────────────────────────────────────────────────────────
def correr_simulaciones(n: int = None, vacunacion: bool = True,
                        verbose: bool = True) -> tuple:
    """
    Ejecuta n replicas independientes del modelo SEIR.
    Valida el generador con las 6 pruebas del Punto 3 antes de simular.
    """
    if n is None:
        n = N_SIMULACIONES

    tag = "CON vacunacion" if vacunacion else "SIN vacunacion"
    validar_generador(verbose=verbose)

    if verbose:
        print(f"\n  Ejecutando {n} simulaciones ({tag})...")

    t0 = time.time()
    resultados = []

    for k in range(n):
        seed_k = BASE_SEED * 1000 + k
        resultados.append(simular_seir(seed_k, vacunacion=vacunacion))
        if verbose and (k + 1) % 200 == 0:
            print(f"    {k+1}/{n}  —  {time.time()-t0:.1f}s")

    elapsed = time.time() - t0
    if verbose:
        print(f"  Completado en {elapsed:.2f}s")

    return resultados, elapsed


# ─────────────────────────────────────────────────────────────────────────
# ESTADISTICAS DESCRIPTIVAS
# ─────────────────────────────────────────────────────────────────────────
def _mean(v): return sum(v) / len(v)

def _std(v):
    m = _mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / max(len(v) - 1, 1))

def _pct(v, p):
    sv = sorted(v)
    return sv[max(0, min(int(p * len(sv)), len(sv) - 1))]

def estadisticas(resultados: list) -> dict:
    """Calcula estadisticos descriptivos sobre la coleccion de replicas."""
    picos     = [r["pico_I"]           for r in resultados]
    dias_pico = [r["dia_pico"]         for r in resultados]
    totales   = [r["total_infectados"] for r in resultados]
    controles = [r["dia_control"]      for r in resultados]
    return {
        "pico_mean"    : _mean(picos),
        "pico_std"     : _std(picos),
        "pico_median"  : _pct(picos, 0.5),
        "pico_min"     : min(picos),
        "pico_max"     : max(picos),
        "dia_pico_mean": _mean(dias_pico),
        "total_mean"   : _mean(totales),
        "total_std"    : _std(totales),
        "total_median" : _pct(totales, 0.5),
        "total_min"    : min(totales),
        "total_max"    : max(totales),
        "control_mean" : _mean(controles),
        "control_std"  : _std(controles),
    }


# ─────────────────────────────────────────────────────────────────────────
# CURVAS PROMEDIO + IC 95%
# ─────────────────────────────────────────────────────────────────────────
def curvas_promedio(resultados: list) -> dict:
    n    = len(resultados)
    dias = len(resultados[0]["S"])
    out  = {}
    for comp in ["S", "E", "I", "R"]:
        series            = [r[comp] for r in resultados]
        means, p025, p975 = [], [], []
        for d in range(dias):
            vals = sorted(s[d] for s in series)
            means.append(sum(vals) / n)
            p025.append(vals[max(0, int(0.025 * n))])
            p975.append(vals[min(n - 1, int(0.975 * n))])
        out[comp] = {"mean": means, "p025": p025, "p975": p975}
    return out


# ─────────────────────────────────────────────────────────────────────────
# ANALISIS DE SENSIBILIDAD (Spearman)
# ─────────────────────────────────────────────────────────────────────────
def analisis_sensibilidad(resultados: list) -> dict:
    params  = ["beta", "p_base", "inc_dias", "inf_dias"]
    totales = [r["total_infectados"] for r in resultados]

    def _rank(v):
        sv    = sorted(enumerate(v), key=lambda t: t[1])
        ranks = [0] * len(v)
        for r, (i, _) in enumerate(sv, 1):
            ranks[i] = r
        return ranks

    def spearman(x, y):
        n  = len(x)
        rx = _rank(x); ry = _rank(y)
        d2 = sum((a - b) ** 2 for a, b in zip(rx, ry))
        return 1 - 6 * d2 / (n * (n ** 2 - 1))

    return {p: spearman([r[p] for r in resultados], totales) for p in params}


# ─────────────────────────────────────────────────────────────────────────
# PUNTO DE ENTRADA
# ─────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("   EpiSim — Modelo SEIR Montecarlo")
    print("=" * 55)

    _cfg = Path(__file__).resolve().parent / "parametros.csv"
    if _cfg.exists():
        cargar_parametros(str(_cfg))
    else:
        print(f"\n[Parametros] Archivo no encontrado: {_cfg.name}")
        print("  Usando valores por defecto del modulo.")

    res_vac,   t_vac   = correr_simulaciones(vacunacion=True)
    res_novac, t_novac = correr_simulaciones(vacunacion=False)

    print("\n  ESTADISTICAS — CON vacunacion:")
    for k, v in estadisticas(res_vac).items():
        print(f"    {k:<18}: {v:.2f}")

    print("\n  ESTADISTICAS — SIN vacunacion:")
    for k, v in estadisticas(res_novac).items():
        print(f"    {k:<18}: {v:.2f}")

    print(f"\n  Tiempo total: {t_vac + t_novac:.2f}s")
