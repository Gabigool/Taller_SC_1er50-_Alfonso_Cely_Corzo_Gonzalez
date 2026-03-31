# Prueba de Kolmogorov-Smirnov para validar uniformidad de numeros pseudoaleatorios
#
# Compara frecuencias ACUMULADAS. Mide que tan lejos esta la distribucion
# acumulada de los datos vs la distribucion uniforme teorica.
#
# Procedimiento:
#   1. Dividir [0, 1) en k intervalos iguales
#   2. Contar frecuencia observada en cada intervalo
#   3. Calcular frecuencia acumulada observada y esperada
#   4. Convertir a proporciones (dividir entre n)
#   5. Calcular diferencia absoluta en cada intervalo
#   6. DMAX = maximo de todas esas diferencias
#
# Criterio de aceptacion:
#   DMAXP = 1.36 / sqrt(n)   para alpha = 0.05
#
#   Si DMAX < DMAXP  -> se acepta la uniformidad de los numeros generados
#   Si DMAX >= DMAXP -> se rechaza la uniformidad de los numeros generados

import math

def _sturges(n):
    """Calcula el numero de intervalos usando la regla de Sturges: k = 1 + 3.322*log10(n)"""
    return max(5, round(1 + 3.322 * math.log10(n)))

def ks_test(numbers, k=None, alpha=0.05):
    """
    Ejecuta el test de Kolmogorov-Smirnov sobre una lista de numeros pseudoaleatorios generados.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        k (int): cantidad de intervalos para la prueba (por defecto 10)
        alpha (float): nivel de significancia para el test (por defecto 0.05)

    Retorna:
        dict: resultados del test con las siguientes claves:
            - dmax            : maxima diferencia encontrada entre proporciones acumuladas
            - dmax_critical   : valor critico DMAXP para el nivel alpha
            - intervals       : lista de tuplas (lower, upper) con los limites de cada intervalo
            - observed_freq   : frecuencia observada por intervalo
            - observed_cumul  : frecuencia acumulada observada por intervalo
            - expected_cumul  : frecuencia acumulada esperada por intervalo
            - prop_observed   : proporcion acumulada observada por intervalo
            - prop_expected   : proporcion acumulada esperada por intervalo
            - differences     : diferencia absoluta entre proporciones acumuladas por intervalo
            - passed          : True si la prueba se pasa, False en caso contrario
    """

    n = len(numbers)
 
    # si no se pasa k, se calcula automaticamente con la regla de Sturges
    if k is None:
        k = _sturges(n)
 
    # construir los k intervalos iguales en [0, 1)
    interval_width = 1.0 / k
    intervals = []
    for i in range(k):
        lower = i * interval_width
        upper = (i + 1) * interval_width
        intervals.append((lower, upper))
 
    # contar frecuencia observada en cada intervalo
    observed_freq = [0] * k
    for r in numbers:
        idx = int(r * k)
        if idx == k:
            idx = k - 1
        observed_freq[idx] += 1
 
    # frecuencia esperada por intervalo es siempre n/k para distribucion uniforme
    expected_freq_per_interval = n / k
 
    # calcular frecuencias acumuladas y proporciones
    observed_cumul = []   # frecuencia acumulada observada
    expected_cumul = []   # frecuencia acumulada esperada
    prop_observed = []    # proporcion acumulada observada
    prop_expected = []    # proporcion acumulada esperada
    differences = []      # diferencia absoluta entre proporciones
 
    cumul_obs = 0
    for i in range(k):
        cumul_obs += observed_freq[i]
        cumul_esp = expected_freq_per_interval * (i + 1)  # n/k * (i+1)
 
        observed_cumul.append(cumul_obs)
        expected_cumul.append(cumul_esp)
 
        p_obs = cumul_obs / n
        p_esp = cumul_esp / n
 
        prop_observed.append(p_obs)
        prop_expected.append(p_esp)
        differences.append(abs(p_obs - p_esp))
 
    # DMAX es la maxima diferencia encontrada
    dmax = max(differences)
 
    # valor critico segun la aproximacion 1.36/sqrt(n) para alpha=0.05
    # para otros alpha se usan constantes distintas:
    #   alpha=0.10 -> 1.22 / sqrt(n)
    #   alpha=0.05 -> 1.36 / sqrt(n)
    #   alpha=0.01 -> 1.63 / sqrt(n)
    if alpha == 0.10:
        constant = 1.22
    elif alpha == 0.01:
        constant = 1.63
    else:
        # por defecto usamos alpha = 0.05
        constant = 1.36
 
    dmax_critical = constant / math.sqrt(n)
 
    passed = dmax < dmax_critical
 
    return {
        "dmax": dmax,
        "dmax_critical": dmax_critical,
        "intervals": intervals,
        "observed_freq": observed_freq,
        "observed_cumul": observed_cumul,
        "expected_cumul": expected_cumul,
        "prop_observed": prop_observed,
        "prop_expected": prop_expected,
        "differences": differences,
        "k": k,
        "passed": passed
    }


def print_ks_test(numbers, k=None, alpha=0.05):
    """
    Ejecuta y muestra los resultados del test de Kolmogorov-Smirnov de forma legible.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        k (int): cantidad de intervalos para la prueba
        alpha (float): nivel de significancia para el test
    """

    result = ks_test(numbers, k, alpha)
    n = len(numbers)
    k_used = result["k"]
 
    # intervalo donde ocurrio la maxima diferencia
    max_idx = result["differences"].index(result["dmax"])
    lo, hi = result["intervals"][max_idx]
 

    print("\n PRUEBA KOLMOGOROV-SMIRNOV")
    print("=" * 50)
    print(f"  n                  : {n}")
    print(f"  k (Sturges)        : {k_used}")
    print(f"  Alpha              : {alpha}")
    print("-" * 50)
    print(f"  DMAX               : {result['dmax']:.6f}")
    print(f"  DMAXP (critico)    : {result['dmax_critical']:.6f}")
    print(f"  Mayor diferencia   : [{lo:.4f}, {hi:.4f})")
    print(f"    P.Obt={result['prop_observed'][max_idx]:.4f}  "
          f"P.Esp={result['prop_expected'][max_idx]:.4f}")
    print("-" * 50)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 50)