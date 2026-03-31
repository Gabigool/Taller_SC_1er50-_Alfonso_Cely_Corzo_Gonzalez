# Prueba de medias para validar la aleatoriedad de numeros pseudoaleatorios
#
# La idea es verificar que la media de los numeros generados sea
# estadisticamente cercana a 0.5, que es la media teorica de U(0,1)
#
# Criterio de aceptacion:
#   Se calcula un intervalo de confianza para la media:
#     LI = 1/2 - Z_{a/2} * (1 / sqrt(12n))
#     LS = 1/2 + Z_{a/2} * (1 / sqrt(12n))
#
#   Si la media muestral cae dentro del intervalo -> se acepta la aleatoriedad de los numeros
#   Si cae fuera -> se rechaza la aleatoriedad del generador

import math
from scipy.stats import norm


def means_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de medias sobre una lista de numeros pseudoaleatorios generados.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        alpha   (float): nivel de significancia para el test (por defecto 0.05)

    Retorna:
        dict: resultados del test con las siguientes claves:
            - mean        : media muestral de los numeros generados
            - lower_bound : límite inferior del intervalo de confianza
            - upper_bound : límite superior del intervalo de confianza
            - z_value     : valor crítico Z para el nivel alpha
            - passed      : booleano indicando si la prueba se pasó (True) o no (False)
    """

    n = len(numbers)

    # media muestral, promedio de todos los Ri generados
    mean = sum(numbers) / n

    # norm.ppf(1 - alpha/2) nos da el Z critico para el nivel de confianza deseado
    # Equivale a DISTR.NORM.ESTAND.INV en Excel
    z_value = norm.ppf(1 - alpha / 2)

    # intervalo de confianza para la media
    # viene de la varianza de U(0,1) que es 1/12
    margin = z_value * (1 / math.sqrt(12 * n))
    lower_bound = 0.5 - margin
    upper_bound = 0.5 + margin

    # la prueba pasa si la media muestral cae dentro del intervalo
    passed = lower_bound <= mean <= upper_bound

    return {
        "mean": mean,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "z_value": z_value,
        "passed": passed
    }


def print_means_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de medias y muestra los resultados de forma legible.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        alpha   (float): nivel de significancia para el test
    """

    result = means_test(numbers, alpha)

    print("\n PRUEBA DE MEDIAS")
    print("=" * 45)
    print(f"  n               : {len(numbers)}")
    print(f"  Alpha           : {alpha}")
    print(f"  Z (critico)     : {result['z_value']:.4f}")
    print(f"  Media muestral  : {result['mean']:.6f}")
    print(f"  Limite inferior : {result['lower_bound']:.6f}")
    print(f"  Limite superior : {result['upper_bound']:.6f}")
    print("-" * 45)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 45)