# Prueba de varianza para validar la aleatoriedad de numeros pseudoaleatorios
#
# La varianza teorica de una distribucion U(0,1) es 1/12 ≈ 0.0833
# La prueba verifica que la varianza muestral sea estadisticamente
# consistente con ese valor usando la distribucion Chi-cuadrado
#
# Criterio de aceptacion:
#   Se construye un intervalo de confianza para la varianza:
#     LI = X2_{a/2} / (12 * (n - 1))
#     LS = X2_{1-(a/2)} / (12 * (n - 1))
#
#   Si la varianza muestral cae dentro del intervalo -> se acepta la aleatoriedad de los numeros
#   Si cae fuera -> se rechaza la aleatoriedad del generador

import math
from scipy.stats import chi2


def variance_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de varianza sobre una lista de numeros pseudoaleatorios generados.

    Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        alpha   (float): nivel de significancia, por defecto 0.05 (95% de confianza)

    Retorna:
        dict: resultados del test con las siguientes claves:
            - variance    : varianza muestral
            - lower_bound : límite inferior del intervalo de confianza
            - upper_bound : límite superior del intervalo de confianza
            - chi2_lower  : valor crítico de chi-cuadrado para alpha/2
            - chi2_upper  : valor crítico de chi-cuadrado para 1 - alpha/2
            - passed      : True si la prueba se pasa, False en caso contrario
    """

    n = len(numbers)

    # media muestral necesaria para calcular la varianza
    mean = sum(numbers) / n

    # varianza muestral con n-1 en el denominador (varianza insesgada)
    variance = sum((r - mean) ** 2 for r in numbers) / (n - 1)

    # valores criticos de chi-cuadrado con n-1 grados de libertad
    # chi2.ppf(p, df) equivale a PRUEBA.CHI.INV en Excel
    degrees_of_freedom = n - 1
    chi2_lower = chi2.ppf(alpha / 2, df=degrees_of_freedom)
    chi2_upper = chi2.ppf(1 - alpha / 2, df=degrees_of_freedom)

    # intervalo de confianza para la varianza
    # el 12 viene de que la varianza teorica de U(0,1) es 1/12
    lower_bound = chi2_lower / (12 * (n - 1))
    upper_bound = chi2_upper / (12 * (n - 1))

    # la prueba pasa si la varianza muestral cae dentro del intervalo
    passed = lower_bound <= variance <= upper_bound

    return {
        "variance": variance,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "chi2_lower": chi2_lower,
        "chi2_upper": chi2_upper,
        "passed": passed
    }


def print_variance_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de varianza y muestra los resultados de forma legible.

     Parámetros:
        numbers (list[float]): numeros pseudoaleatorios generados
        alpha   (float): nivel de significancia para el test
    """

    result = variance_test(numbers, alpha)

    print("\n PRUEBA DE VARIANZA")
    print("=" * 45)
    print(f"  n                 : {len(numbers)}")
    print(f"  Alpha             : {alpha}")
    print(f"  Chi2 (a/2)        : {result['chi2_lower']:.6f}")
    print(f"  Chi2 (1-a/2)      : {result['chi2_upper']:.6f}")
    print(f"  Varianza muestral : {result['variance']:.6f}")
    print(f"  Varianza teorica  : {1/12:.6f}")
    print(f"  Limite inferior   : {result['lower_bound']:.6f}")
    print(f"  Limite superior   : {result['upper_bound']:.6f}")
    print("-" * 45)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 45)