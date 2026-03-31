# Prueba Chi-cuadrado para validar uniformidad de numeros pseudoaleatorios
#
# La idea es dividir el intervalo [0, 1) en k intervalos iguales y verificar
# que los numeros generados se distribuyan uniformemente entre ellos.
# Si los numeros son uniformes, cada intervalo deberia tener aproximadamente
# la misma cantidad de numeros (n/k).
# 
# Estadistico de prueba:
#   chi2_calc = sum( (fo_i - fe_i)^2 / fe_i )  para i = 1..k
#
#   donde:
#     fo_i = frecuencia observada en el intervalo i
#     fe_i = frecuencia esperada = n / k  (igual para todos los intervalos)
#
# Criterio de aceptacion:
#   gl = k - 1  (grados de libertad)
#   chi2_critico = chi2.ppf(1 - alpha, df=gl)
#
#   Si chi2_calc < chi2_critico -> se aceptan los números como uniformes
#   Si chi2_calc >= chi2_critico -> se rechazan los números como uniformes

from scipy.stats import chi2
import math

def _sturges(n):
    """Calcula el numero de intervalos usando la regla de Sturges: k = 1 + 3.322*log10(n)"""
    return max(5, round(1 + 3.322 * math.log10(n)))


def chi_square_test(numbers, k=None, alpha=0.05):
    """
    Ejecuta la prueba de chi-cuadrado sobre una lista de numeros pseudoaleatorios generados.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        k (int): cantidad de intervalos para la prueba (regla de Sturges)
        alpha (float): nivel de significancia para el test (por defecto 0.05)

    Retorna:
        dict: resultados del test con las siguientes claves:
            - chi2_calculated : estadistico chi-cuadrado calculado
            - chi2_critical   : valor critico chi-cuadrado
            - degrees_freedom : grados de libertad (k - 1)
            - observed_freq   : lista de frecuencias observadas por intervalo
            - expected_freq   : frecuencia esperada por intervalo (misma para todos)
            - intervals       : list of (lower, upper) bounds per interval
            - k               : cantidad de intervalos usados
            - passed          : True if test passed, False otherwise
    """

    n = len(numbers)

    # k se calcula automaticamente con la regla de Sturges
    # k = 1 + 3.322 * log10(n), con minimo de 5 intervalos
    if k is None:
        k = _sturges(n)

    # advertencia si n es muy pequeno para k=10
    expected_freq = n / k
    if expected_freq < 5:
        print(f"Advertencia: frecuencia esperada ({expected_freq:.1f}) < 5, "
              f"se recomienda usar al menos {k * 5} numeros con k={k}")

    # construir los k intervalos iguales en [0, 1)
    # cada intervalo tiene ancho = 1/k
    interval_width = 1.0 / k
    intervals = []
    for i in range(k):
        lower = i * interval_width
        upper = (i + 1) * interval_width
        intervals.append((lower, upper))

    # contar cuantos numeros caen en cada intervalo (frecuencia observada)
    observed_freq = [0] * k
    for r in numbers:
        # calculamos directamente el indice del intervalo donde cae r
        # int(r * k) nos da el indice sin necesidad de recorrer todos los intervalos
        idx = int(r * k)
        # el ultimo valor (r = 1.0 exacto) caeria fuera, lo metemos al ultimo intervalo
        if idx == k:
            idx = k - 1
        observed_freq[idx] += 1

    # estadistico chi-cuadrado
    # sumamos (fo - fe)^2 / fe para cada intervalo
    chi2_calculated = sum(
        (observed_freq[i] - expected_freq) ** 2 / expected_freq
        for i in range(k)
    )

    # grados de libertad y valor critico
    degrees_freedom = k - 1
    chi2_critical = chi2.ppf(1 - alpha, df=degrees_freedom)

    passed = chi2_calculated < chi2_critical

    return {
        "chi2_calculated": chi2_calculated,
        "chi2_critical": chi2_critical,
        "degrees_freedom": degrees_freedom,
        "observed_freq": observed_freq,
        "expected_freq": expected_freq,
        "intervals": intervals,
        "k": k,
        "passed": passed
    }


def print_chi_square_test(numbers, k=None, alpha=0.05):
    """
    Ejecuta la prueba de chi-cuadrado y muestra los resultados de forma legible.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        k (int): cantidad de intervalos para la prueba
        alpha (float): nivel de significancia para el test
    """

    result = chi_square_test(numbers, k, alpha)
    k_used = result["k"]
 
    # intervalo con mayor desviacion, util para detectar donde falla si no cumple
    max_dev_idx = max(range(k_used),
                      key=lambda i: abs(result["observed_freq"][i] - result["expected_freq"]))
    lo, hi = result["intervals"][max_dev_idx]
 
    print("\n PRUEBA CHI-CUADRADO")
    print("=" * 50)
    print(f"  n                  : {len(numbers)}")
    print(f"  k (Sturges)        : {k_used}")
    print(f"  Alpha              : {alpha}")
    print(f"  Grados de libertad : {result['degrees_freedom']}")
    print(f"  Frec. esperada     : {result['expected_freq']:.4f}")
    print("-" * 50)
    print(f"  Chi2 calculado     : {result['chi2_calculated']:.6f}")
    print(f"  Chi2 critico       : {result['chi2_critical']:.6f}")
    print(f"  Mayor desviacion   : [{lo:.4f}, {hi:.4f})")
    print(f"    Fo={result['observed_freq'][max_dev_idx]}  Fe={result['expected_freq']:.2f}")
    print("-" * 50)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 50)