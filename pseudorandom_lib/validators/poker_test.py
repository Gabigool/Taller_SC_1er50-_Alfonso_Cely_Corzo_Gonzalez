# Prueba de Poker para validar aleatoriedad de numeros pseudoaleatorios
#
# La idea es tomar los 5 primeros digitos decimales de cada numero generado
# y clasificarlos segun patrones, igual que manos de poker.
# Si los numeros son realmente aleatorios, la frecuencia de cada patron
# deberia coincidir con su probabilidad teorica.
#
# El estadistico es Chi-cuadrado:
#   chi2_calc = sum( (Oi - Ei)^2 / Ei )
#
# Criterio de aceptacion:
#   gl = numero de categorias - 1 = 6
#   chi2_critico = chi2.ppf(1 - alpha, df=gl)
#
#   Si chi2_calc < chi2_critico -> se acepta la no correlacion serial de los numeros
#   Si chi2_calc >= chi2_critico -> se rechaza la no correlacion serial de los numeros

from scipy.stats import chi2

# nombres completos para imprimir
POKER_NAMES = {
    "D": "Todos diferentes",
    "O": "Un par",
    "T": "Dos pares",
    "K": "Tercia",
    "F": "Full House",
    "P": "Poker",
    "Q": "Quintuple"
}

# probabilidades teoricas de cada categoria
POKER_PROBS = {
    "D": 0.3024,   # todos diferentes
    "O": 0.5040,   # un par
    "T": 0.1080,   # dos pares
    "K": 0.0720,   # tercia
    "F": 0.0090,   # full house (par + tercia)
    "P": 0.0045,   # poker (cuatro iguales)
    "Q": 0.0001    # quintuple (cinco iguales)
}


def _get_five_digits(number):
    """
    Extrae los primeros 5 digitos decimales de los números generados.
    Por ejemplo: 0.51877 -> [5, 1, 8, 7, 7]

    Parámetros:
        number (float): numero pseudoaleatorio en [0, 1)

    Retorna:
        list[int]: Lista de los 5 digitos decimales como enteros
    """

    # multiplicamos por 100000 y truncamos para quedarnos con 5 digitos
    five_digit_int = int(number * 100000)

    # extraemos cada digito por separado
    digits = []
    temp = five_digit_int
    for _ in range(5):
        digits.append(temp % 10)
        temp = temp // 10

    # los digitos quedaron en orden invertido, los volteamos
    digits.reverse()
    return digits


def _classify_hand(digits):
    """
    Clasifica una lista de 5 digitos en una categoria de mano de poker.

    Parámetros:
        digits (list[int]): Lista de 5 digitos

    Retorna:
        str: Categoria de mano: "D", "O", "T", "K", "F", "P" o "Q"
    """

    # contamos cuantas veces aparece cada digito
    counts = {}
    for d in digits:
        counts[d] = counts.get(d, 0) + 1

    # ordenamos las frecuencias de mayor a menor para identificar el patron
    freq = sorted(counts.values(), reverse=True)

    if freq[0] == 5:
        return "Q"
    elif freq[0] == 4:
        return "P"
    elif freq[0] == 3 and freq[1] == 2:
        return "F"
    elif freq[0] == 3:
        return "K"
    elif freq[0] == 2 and freq[1] == 2:
        return "T"
    elif freq[0] == 2:
        return "O"
    else:
        return "D"


def poker_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de poker sobre una lista de numeros pseudoaleatorios.

    Parámetros:
        numbers (list[float]): lista de numeros pseudoaleatorios en [0, 1)
        alpha (float): nivel de significancia para la prueba (default 0.05)

    Retorna:
        dict: resultado de la prueba con las siguientes claves:
            - chi2_calculated : valor calculado del estadistico chi-cuadrado
            - chi2_critical   : valor crítico del chi-cuadrado
            - degrees_freedom : grados de libertad
            - observed        : dict con conteo observado por categoria
            - expected        : dict con conteo esperado por categoria
            - passed          : True si la prueba se pasa, False si no se pasa
    """

    n = len(numbers)

    # clasificar cada numero en su categoria
    observed = {cat: 0 for cat in POKER_PROBS}
    for r in numbers:
        digits = _get_five_digits(r)
        category = _classify_hand(digits)
        observed[category] += 1

    # frecuencia esperada para cada categoria = n * probabilidad teorica
    expected = {cat: n * prob for cat, prob in POKER_PROBS.items()}

    # estadistico chi-cuadrado sumando sobre todas las categorias
    chi2_calculated = sum(
        (observed[cat] - expected[cat]) ** 2 / expected[cat]
        for cat in POKER_PROBS
        if expected[cat] > 0   # evitar division por cero en categorias muy raras
    )

    # grados de libertad = numero de categorias - 1
    degrees_freedom = len(POKER_PROBS) - 1
    chi2_critical = chi2.ppf(1 - alpha, df=degrees_freedom)

    passed = chi2_calculated < chi2_critical

    return {
        "chi2_calculated": chi2_calculated,
        "chi2_critical": chi2_critical,
        "degrees_freedom": degrees_freedom,
        "observed": observed,
        "expected": expected,
        "passed": passed
    }


def print_poker_test(numbers, alpha=0.05):
    """
    Ejecuta la prueba de poker y muestra los resultados en un formato legible.

    Parámetros:
        numbers (list[float]): lista de numeros pseudoaleatorios en [0, 1)
        alpha (float): nivel de significancia para la prueba (default 0.05)
    """

    result = poker_test(numbers, alpha)
    n = len(numbers)

    print("\n PRUEBA DE POKER")
    print("=" * 65)
    print(f"  n                  : {n}")
    print(f"  Alpha              : {alpha}")
    print(f"  Grados de libertad : {result['degrees_freedom']}")
    print("-" * 65)
    print(f"  {'Cat':<4} {'Categoria':<22} {'Prob':>6} {'Oi':>6} "
          f"{'Ei':>8} {'(Oi-Ei)^2/Ei':>13}")
    print("-" * 65)

    for cat, prob in POKER_PROBS.items():
        oi = result["observed"][cat]
        ei = result["expected"][cat]
        if ei > 0:
            contrib = (oi - ei) ** 2 / ei
        else:
            contrib = 0.0
        print(f"  {cat:<4} {POKER_NAMES[cat]:<22} {prob:>6.4f} {oi:>6} "
              f"{ei:>8.4f} {contrib:>13.5f}")

    print("-" * 65)
    print(f"  Chi2 calculado     : {result['chi2_calculated']:.6f}")
    print(f"  Chi2 critico       : {result['chi2_critical']:.6f}")
    print("-" * 65)
    if result["passed"]:
        print("  Resultado: CUMPLE")
    else:
        print("  Resultado: NO CUMPLE")
    print("=" * 65)