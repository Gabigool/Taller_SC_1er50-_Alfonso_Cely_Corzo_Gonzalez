# Prueba de rachas para validar independencia de numeros pseudoaleatorios
#
# Esta prueba verifica que los numeros sean INDEPENDIENTES entre si, es decir que no
# haya patrones de subidas y bajadas en la secuencia.
#
# Procedimiento:
#   1. Clasificar cada numero como '+' si >= 0.5, '-' si < 0.5
#   2. Contar n+ (total de '+') y n- (total de '-')
#   3. Contar R = numero total de rachas (secuencias consecutivas del mismo signo)
#   4. Calcular media y varianza esperadas de R:
#        mu_R  = (2*n+ * n-) / n  +  1
#        var_R = (2*n+ * n- * (2*n+ * n- - n)) / (n^2 * (n-1))
#   5. Calcular estadistico Z:
#        Z = (R - mu_R) / sqrt(var_R)
#
# Criterio de aceptacion con alpha = 0.05:
#   Z critico = 1.96
#   Si -1.96 <= Z <= 1.96 -> se acepta la independencia de los numeros
#   Si Z < -1.96 o Z > 1.96 -> se rechaza la independencia de los numeros

import math
from scipy.stats import norm


def runs_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de rachas sobre una lista de numeros pseudoaleatorios.

    Parámetros:
        numbers (list[float]): lista de numeros pseudoaleatorios en [0, 1)
        alpha (float): nivel de significancia para la prueba (por defecto 0.05)

    Retorna:
        dict: resultado de la prueba con las siguientes claves:
            - z_calculated  : valor calculado del estadistico Z
            - z_critical    : valor critico de Z para alpha/2
            - total_runs    : numero total de rachas (R)
            - n_plus        : cuenta de numeros >= 0.5
            - n_minus       : cuenta de numeros < 0.5
            - mu_r          : media esperada de R
            - var_r         : varianza esperada de R
            - signs         : lista de signos '+' y '-'
            - passed        : True si la prueba se pasa, False si no se pasa
    """

    n = len(numbers)

    # paso 1: clasificar cada numero como '+' o '-' respecto a la mediana teorica
    signs = []
    for r in numbers:
        if r >= 0.5:
            signs.append("+")
        else:
            signs.append("-")

    # paso 2: contar n+ y n-
    n_plus  = signs.count("+")
    n_minus = signs.count("-")

    # paso 3: contar el total de rachas
    # una racha cambia cada vez que el signo actual es diferente al anterior
    total_runs = 1  # siempre hay al menos una racha si hay numeros
    for i in range(1, n):
        if signs[i] != signs[i - 1]:
            total_runs += 1

    # paso 4: media y varianza esperadas de R
    mu_r  = (2 * n_plus * n_minus) / n + 1
    var_r = (2 * n_plus * n_minus * (2 * n_plus * n_minus - n)) / (n ** 2 * (n - 1))

    # paso 5: estadistico Z
    z_calculated = (total_runs - mu_r) / math.sqrt(var_r)

    # valor critico Z para alpha/2
    z_critical = norm.ppf(1 - alpha / 2)

    # criterio: -z_critico <= Z <= z_critico
    passed = -z_critical <= z_calculated <= z_critical

    return {
        "z_calculated": z_calculated,
        "z_critical": z_critical,
        "total_runs": total_runs,
        "n_plus": n_plus,
        "n_minus": n_minus,
        "mu_r": mu_r,
        "var_r": var_r,
        "signs": signs,
        "passed": passed
    }


def print_runs_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de rachas y muestra los resultados en un formato legible.

    Parámetros:
        numbers (list[float]): lista de numeros pseudoaleatorios en [0, 1)
        alpha (float): nivel de significancia para la prueba (por defecto 0.05)
    """

    result = runs_test(numbers, alpha)
    n = len(numbers)

    # mostramos los primeros 50 signos para no llenar la consola
    signs_preview = result["signs"][:50]
    signs_str = " ".join(signs_preview)
    if n > 50:
        signs_str += f" ... ({n - 50} mas)"

    print("=" * 50)
    print("\n PRUEBA DE RACHAS")
    print("=" * 50)
    print(f"  n                  : {n}")
    print(f"  Alpha              : {alpha}")
    print(f"  Mediana            : 0.5 (teorica)")
    print("-" * 50)
    print(f"  Signos (primeros 50):")
    print(f"  {signs_str}")
    print("-" * 50)
    print(f"  Total rachas (R)   : {result['total_runs']}")
    print(f"  Total '+'  (n+)    : {result['n_plus']}")
    print(f"  Total '-'  (n-)    : {result['n_minus']}")
    print("-" * 50)
    print(f"  Media esp. (mu_R)  : {result['mu_r']:.6f}")
    print(f"  Varianza  (var_R)  : {result['var_r']:.6f}")
    print(f"  Z calculado        : {result['z_calculated']:.6f}")
    print(f"  Z critico          : +/- {result['z_critical']:.4f}")
    print("-" * 50)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 50)