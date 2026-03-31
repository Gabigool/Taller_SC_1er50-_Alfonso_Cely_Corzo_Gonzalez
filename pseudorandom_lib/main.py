# Script principal - Libreria de generadores y validadores pseudoaleatorios
#
# Integra todos los generadores implementados:
#   1. Congruencial Lineal
#   2. Congruencial Multiplicativo
#   3. Congruencial Aditivo
#   4. Cuadrados Medios
#   5. Distribucion Uniforme U(a, b)
#   6. Distribucion Normal N(mu, sigma) (inversa aprox.)
#
# Y los valida con las seis pruebas estadisticas:
#   - Prueba de Medias
#   - Prueba de Varianza
#   - Prueba Chi-cuadrado
#   - Prueba Kolmogorov-Smirnov
#   - Prueba de Poker
#   - Prueba de Rachas

import sys
import os

# Garantiza imports correctos sin importar desde donde ejecute VS Code
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# ─── GENERADORES ──────────────────────────────────────────────────────────────
from generators.congruential     import linear_congruential
from generators.congruential_ext import multiplicative_congruential, additive_congruential
from generators.middle_squares   import middle_squares_safe
from distributions.distributions import uniform_transform, normal_transform

# ─── VALIDADORES ──────────────────────────────────────────────────────────────
from validators.means_test     import means_test,     print_means_test
from validators.variance_test  import variance_test,  print_variance_test
from validators.chi_square_test import chi_square_test, print_chi_square_test
from validators.ks_test        import ks_test,        print_ks_test
from validators.poker_test     import poker_test,     print_poker_test
from validators.runs_test      import runs_test,      print_runs_test

# ─── CARGA DE SEMILLAS ────────────────────────────────────────────────────────
from utils.seed_loader import load_seeds, print_load_report


# ══════════════════════════════════════════════════════════════════════════════
# PARAMETROS GLOBALES
# ══════════════════════════════════════════════════════════════════════════════

SEED  = 1773713507   # semilla principal
N     = 1000000      # cantidad de numeros a generar
ALPHA = 0.05         # nivel de significancia para todas las pruebas


# ══════════════════════════════════════════════════════════════════════════════
# FUNCIONES AUXILIARES
# ══════════════════════════════════════════════════════════════════════════════

def separador(titulo):
    ancho = 60
    print("\n" + "═" * ancho)
    print(f"  {titulo}")
    print("═" * ancho)


def correr_pruebas(numeros, alpha=ALPHA):
    """
    Ejecuta las seis pruebas estadisticas sobre una lista de numeros
    y retorna un resumen de resultados.

    Parametros:
        numeros (list[float]): numeros pseudoaleatorios a validar
        alpha   (float)      : nivel de significancia

    Retorna:
        dict: nombre de prueba -> booleano (True = cumple)
    """
    print_means_test(numeros, alpha=alpha)
    print()
    print_variance_test(numeros, alpha=alpha)
    print()
    print_chi_square_test(numeros, alpha=alpha)
    print()
    print_ks_test(numeros, alpha=alpha)
    print()
    print_poker_test(numeros, alpha=alpha)
    print()
    print_runs_test(numeros, alpha=alpha)

    return {
        "Medias"             : means_test(numeros, alpha)["passed"],
        "Varianza"           : variance_test(numeros, alpha)["passed"],
        "Chi-cuadrado"       : chi_square_test(numeros, alpha=alpha)["passed"],
        "Kolmogorov-Smirnov" : ks_test(numeros, alpha=alpha)["passed"],
        "Poker"              : poker_test(numeros, alpha)["passed"],
        "Rachas"             : runs_test(numeros, alpha)["passed"],
    }


def imprimir_resumen(nombre_generador, resultados):
    """
    Imprime el resumen de pruebas aprobadas/rechazadas para un generador.

    Parametros:
        nombre_generador (str) : nombre del metodo de generacion
        resultados       (dict): resultado de correr_pruebas()
    """
    print("\n" + "─" * 60)
    print(f"  RESUMEN - {nombre_generador}")
    print("─" * 60)
    aprobadas = 0
    for prueba, paso in resultados.items():
        estado = "CUMPLE  ✓" if paso else "NO CUMPLE ✗"
        print(f"  {prueba:<22} : {estado}")
        if paso:
            aprobadas += 1
    print("─" * 60)
    print(f"  Pruebas aprobadas  : {aprobadas} / {len(resultados)}")
    print("─" * 60)


# ══════════════════════════════════════════════════════════════════════════════
# 1. CARGA DE SEMILLAS DESDE ARCHIVO
# ══════════════════════════════════════════════════════════════════════════════

separador("CARGA DE SEMILLAS DESDE ARCHIVO")

# intentar cargar desde CSV; si no existe, usar semilla por defecto
ruta_csv = os.path.join(os.path.dirname(__file__), "seeds", "semillas.csv")
ruta_txt = os.path.join(os.path.dirname(__file__), "seeds", "semillas.txt")

if os.path.isfile(ruta_csv):
    resultado_carga = load_seeds(ruta_csv, column="seed")
    print_load_report(resultado_carga)
    semillas_externas = resultado_carga["seeds"]
elif os.path.isfile(ruta_txt):
    resultado_carga = load_seeds(ruta_txt)
    print_load_report(resultado_carga)
    semillas_externas = resultado_carga["seeds"]
else:
    print("  Archivos de semillas no encontrados. Usando semilla por defecto.")
    semillas_externas = [SEED]

# usar la primera semilla valida del archivo (o la por defecto)
semilla_activa = semillas_externas[0] if semillas_externas else SEED
print(f"\n  Semilla activa para esta ejecucion: {semilla_activa}")


# ══════════════════════════════════════════════════════════════════════════════
# 2. CONGRUENCIAL LINEAL
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR CONGRUENCIAL LINEAL")
print(f"  Semilla : {semilla_activa} | N = {N} | Alpha = {ALPHA}")
print(f"  Params  : a=1664525, c=1013904223, g=32")

numeros_lineal = linear_congruential(seed=semilla_activa, n=N)

print(f"\n  Primeros 5 numeros: {[round(r, 6) for r in numeros_lineal[:5]]}")

resultados_lineal = correr_pruebas(numeros_lineal)
imprimir_resumen("CONGRUENCIAL LINEAL", resultados_lineal)


# ══════════════════════════════════════════════════════════════════════════════
# 3. CONGRUENCIAL MULTIPLICATIVO
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR CONGRUENCIAL MULTIPLICATIVO")

# la semilla debe ser impar para periodo maximo; si es par, se le suma 1
semilla_mult = semilla_activa if semilla_activa % 2 != 0 else semilla_activa + 1
print(f"  Semilla : {semilla_mult} | N = {N} | Alpha = {ALPHA}")
print(f"  Params  : a=69069, g=32  (a mod 8 = {69069 % 8})")

numeros_mult = multiplicative_congruential(seed=semilla_mult, n=N)

print(f"\n  Primeros 5 numeros: {[round(r, 6) for r in numeros_mult[:5]]}")

resultados_mult = correr_pruebas(numeros_mult)
imprimir_resumen("CONGRUENCIAL MULTIPLICATIVO", resultados_mult)


# ══════════════════════════════════════════════════════════════════════════════
# 4. CONGRUENCIAL ADITIVO
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR CONGRUENCIAL ADITIVO")
print(f"  Semilla : {semilla_activa} | N = {N} | Alpha = {ALPHA}")
print(f"  Params  : k=55, j=24 (par de Fibonacci retrasado, periodo ~2^55)")

numeros_adit = additive_congruential(seed=semilla_activa, n=N)

print(f"\n  Primeros 5 numeros: {[round(r, 6) for r in numeros_adit[:5]]}")

resultados_adit = correr_pruebas(numeros_adit)
imprimir_resumen("CONGRUENCIAL ADITIVO", resultados_adit)


# ══════════════════════════════════════════════════════════════════════════════
# 5. CUADRADOS MEDIOS
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR CUADRADOS MEDIOS (VON NEUMANN)")

# buscar semilla de 4 digitos entre las cargadas, o usar 1234 por defecto
semilla_cm = next((s for s in semillas_externas if 1000 <= s <= 9999), 1234)
print(f"  Semilla : {semilla_cm} | digits = 4 | Alpha = {ALPHA}")
print(f"  Nota    : este metodo puede degenerar (periodo variable e impredecible)")

numeros_cm, completo, iter_deg = middle_squares_safe(seed=semilla_cm, n=N, digits=4)

if completo:
    print(f"\n  Se generaron {len(numeros_cm)} numeros sin degeneracion.")
else:
    print(f"\n  ADVERTENCIA: degeneracion en iteracion {iter_deg}.")
    print(f"  Se generaron {len(numeros_cm)} numeros antes de degenerar.")

if len(numeros_cm) >= 100:
    print(f"  Primeros 5 numeros: {[round(r, 6) for r in numeros_cm[:5]]}")
    resultados_cm = correr_pruebas(numeros_cm)
    imprimir_resumen("CUADRADOS MEDIOS", resultados_cm)
else:
    print(f"  Muestra insuficiente ({len(numeros_cm)} numeros) para pruebas estadisticas.")
    print("  Recomendacion: usar una semilla diferente con mayor periodo.")


# ══════════════════════════════════════════════════════════════════════════════
# 6. DISTRIBUCION UNIFORME U(a, b)
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR DISTRIBUCION UNIFORME U(a, b)")

LOWER, UPPER = 2.0, 8.0
print(f"  Semilla : {semilla_activa} | N = {N} | Intervalo = [{LOWER}, {UPPER})")
print(f"  Formula : Ni = {LOWER} + ({UPPER} - {LOWER}) * Ri")

numeros_unif = uniform_transform(seed=semilla_activa, n=N, lower=LOWER, upper=UPPER)

# para validar uniformidad, normalizamos de vuelta a [0,1) antes de las pruebas
numeros_unif_norm = [(x - LOWER) / (UPPER - LOWER) for x in numeros_unif]

print(f"\n  Primeros 5 Ni  : {[round(r, 4) for r in numeros_unif[:5]]}")
print(f"  Primeros 5 norm: {[round(r, 6) for r in numeros_unif_norm[:5]]}")
print(f"\n  Pruebas aplicadas sobre Ri normalizados (base del generador):")

resultados_unif = correr_pruebas(numeros_unif_norm)
imprimir_resumen("UNIFORME U(a,b) - base normalizada", resultados_unif)


# ══════════════════════════════════════════════════════════════════════════════
# 7. DISTRIBUCION NORMAL N(mu, sigma) (inversa aprox.)
# ══════════════════════════════════════════════════════════════════════════════

separador("GENERADOR DISTRIBUCION NORMAL N(mu, sigma) (inversa aprox.)")

MU, SIGMA = 0.5, 0.15
print(f"  Semilla : {semilla_activa} | N = {N} | mu = {MU} | sigma = {SIGMA}")
print(f"  Metodo  : Inversa aprox. de la CDF normal estandar (Zi = Phi^-1(Ri))")
print(f"  Escala  : Xi = mu + sigma * Zi  ->  Xi ~ N(mu, sigma)")

try:
    numeros_norm = normal_transform(seed=semilla_activa, n=N, mu=MU, sigma=SIGMA)
    mean_x = sum(numeros_norm) / len(numeros_norm)
    var_x = sum((x - mean_x) ** 2 for x in numeros_norm) / (len(numeros_norm) - 1)
    std_x = var_x ** 0.5

    print(f"\n  Primeros 5 Xi : {[round(x, 6) for x in numeros_norm[:5]]}")
    print(f"  Min Xi        : {min(numeros_norm):.6f}")
    print(f"  Max Xi        : {max(numeros_norm):.6f}")
    print(f"  Media muestral: {mean_x:.6f}   (teorica: {MU})")
    print(f"  Std. muestral : {std_x:.6f}   (teorica: {SIGMA})")
except ValueError as e:
    print(f"\n  ERROR: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# 8. RESUMEN GENERAL DE TODOS LOS GENERADORES
# ══════════════════════════════════════════════════════════════════════════════

separador("RESUMEN GENERAL - TODOS LOS GENERADORES")

todos = {
    "Congruencial Lineal"       : resultados_lineal,
    "Congruencial Multiplicativo": resultados_mult,
    "Congruencial Aditivo"      : resultados_adit,
}
if len(numeros_cm) >= 100:
    todos["Cuadrados Medios"] = resultados_cm
todos["Uniforme U(a,b)"] = resultados_unif

pruebas_keys = ["Medias", "Varianza", "Chi-cuadrado", "Kolmogorov-Smirnov", "Poker", "Rachas"]

# encabezado
abrevs = ["Med", "Var", "Chi", "K-S", "Pok", "Rac"]
header = f"  {'Generador':<32}"
for ab in abrevs:
    header += f" {ab:>4}"
header += f"  Total"
print(header)
print("  " + "─" * 58)

for gen, res in todos.items():
    fila = f"  {gen:<32}"
    total = 0
    for p in pruebas_keys:
        val = res.get(p, None)
        if val is not None and bool(val):
            fila += f"    ✓"
            total += 1
        elif val is not None and not bool(val):
            fila += f"    ✗"
        else:
            fila += f"  N/A"
    fila += f"  {total}/{len(pruebas_keys)}"
    print(fila)

print("\n  ✓ = CUMPLE  |  ✗ = NO CUMPLE  |  N/A = no aplica")
print("═" * 60 + "\n")
