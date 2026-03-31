# Generadores congruenciales multiplicativo y aditivo
#
# ─── CONGRUENCIAL MULTIPLICATIVO ──────────────────────────────────────────────
#
# Formula:
#   x_{i+1} = (a * x_i) mod m
#
# Es un caso especial del congruencial lineal con c = 0.
# Restriccion critica: la semilla NO puede ser 0 (la secuencia quedaria en 0).
#
# Para periodo maximo con m = 2^g se necesita:
#   - a mod 8 = 3 o a mod 8 = 5
#   - semilla impar (par no tiene periodo maximo con m potencia de 2)
#
# Parametros por defecto: a = 69069 (clasico de Marsaglia), g = 32
#
# ─── CONGRUENCIAL ADITIVO ─────────────────────────────────────────────────────
#
# Formula:
#   x_{n} = (x_{n-k} + x_{n-j}) mod m     con 0 < j < k
#
# Requiere un vector de k semillas iniciales para arrancar.
# Esas semillas se generan internamente con el congruencial lineal.
#
# Par clasico: (k=55, j=24) — periodo aproximado 2^55
# Referencia: Knuth, D.E., The Art of Computer Programming, Vol. 2, Sec. 3.2.2

from collections import deque

def multiplicative_congruential(seed, n, a=69069, g=32):
    """
    Genera n numeros pseudoaleatorios usando el metodo congruencial multiplicativo.

    Parametros:
        seed (int): semilla inicial, debe ser impar y distinto de 0
        n    (int): cantidad de numeros a generar
        a    (int): multiplicador (por defecto 69069, cumple a mod 8 = 5)
        g    (int): exponente para m = 2^g (por defecto 32)

    Retorna:
        list[float]: lista de n numeros en el rango [0, 1)

    Lanza:
        ValueError: si seed es 0 (la secuencia degeneraria inmediatamente)
    """

    if seed == 0:
        raise ValueError("La semilla no puede ser 0 en el metodo multiplicativo.")

    m = 2 ** g
    numbers = []
    x = seed

    for _ in range(n):
        x  = (a * x) % m          # formula multiplicativa: c = 0
        ri = x / m                 # normalizar a [0, 1)
        numbers.append(ri)

    return numbers


def additive_congruential(seed, n, k=55, j=24, g=32):
    """
    Genera n numeros pseudoaleatorios usando el metodo congruencial aditivo
    (Fibonacci retrasado). El vector inicial de k valores se genera con el
    congruencial lineal de Numerical Recipes.

    Parametros:
        seed (int): semilla para inicializar el vector de k valores
        n    (int): cantidad de numeros a generar
        k    (int): rezago mayor (por defecto 55)
        j    (int): rezago menor (por defecto 24)
        g    (int): exponente para m = 2^g (por defecto 32)

    Retorna:
        list[float]: lista de n numeros en el rango [0, 1)

    Lanza:
        ValueError: si j >= k (los rezagos deben cumplir 0 < j < k)
    """

    if not (0 < j < k):
        raise ValueError(
            f"Los rezagos deben cumplir 0 < j < k. "
            f"Se recibio j={j}, k={k}."
        )

    m = 2 ** g

    # --- inicializar el historial de k valores con el congruencial lineal ---
    # parametros de Numerical Recipes para el arranque
    a_init = 1664525
    c_init = 1013904223

    history = deque(maxlen=k)   # buffer circular de tamano k
    x = int(seed) % m

    for _ in range(k):
        x = (a_init * x + c_init) % m
        history.append(x)

    # En este punto:
    #   history[0]      = x_{n-k}  (el mas antiguo, rezago k)
    #   history[k-1]    = x_{n-1}  (el mas reciente)
    #   history[k-j]    = x_{n-j}  (rezago j desde el frente)

    # --- generar n numeros con la formula aditiva ---
    numbers = []

    for _ in range(n):
        # x_{new} = (x_{n-k} + x_{n-j}) mod m
        # history[0]     es siempre x_{n-k} (el mas antiguo del deque)
        # history[k - j] es x_{n-j} contando desde el mas antiguo
        new_val = (history[0] + history[k - j]) % m
        history.append(new_val)   # desplaza automaticamente: el mas antiguo sale
        numbers.append(new_val / m)

    return numbers