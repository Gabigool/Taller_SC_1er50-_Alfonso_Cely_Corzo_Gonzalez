# Generadores de numeros pseudoaleatorios basados en metodos congruenciales
# Metodos implementados: Lineal, Multiplicativo, Aditivo
#
# Formula general congruencial lineal:
#   x_{i+1} = (a * x_i + c) mod m
#
# Para garantizar periodo maximo en congruencial lineal se necesita:
#   1. c y m deben ser coprimos (mcd(c, m) = 1)
#   2. a - 1 debe ser divisible por todos los factores primos de m
#   3. Si 4 divide a m, entonces 4 debe dividir a (a - 1)
#
# Como usamos m = 2^g, los factores primos de m son solo {2}
# entonces a - 1 debe ser par, o sea a debe ser impar
# y como 4 | m siempre (para g >= 2), necesitamos 4 | (a-1)
# eso significa a = 1 + 4t para algun entero t
#
# Parametros por defecto que cumplen todo esto:
#   seed = 12345
#   a = 1664525   -> a - 1 = 1664524, divisible por 4
#   c = 1013904223 -> impar, coprimo con cualquier potencia de 2
#   g = 32        -> m = 2^32 = 4294967296
#
# Estos parametros son los del generador de Numerical Recipes, conocidos
# por tener buen comportamiento estadistico

import numpy as np

def linear_congruential(seed, n, a=1664525, c=1013904223, g=32):
    """
    Genera n numeros pseudoaleatorios usando el metodo congruencial lineal.
 
    Parametros:
        seed (int): semilla inicial (X0)
        n    (int): cantidad de numeros a generar
        a    (int): multiplicador
        c    (int): incremento
        g    (int): exponente para calcular m = 2^g
 
    Retorna:
        numpy.ndarray: array de n numeros en el rango [0, 1)
    """
 
    m = 2 ** g  # modulo
 
    # preallocamos el array con numpy para que sea mas eficiente
    # con n grandes (ej: simulaciones de caminatas con 1.000.000 de pasos)
    result = np.empty(n, dtype=np.float64)
    x = int(seed) % m  # aseguramos que la semilla este dentro del rango
 
    for i in range(n):
        x = (a * x + c) % m       # formula congruencial lineal
        result[i] = x / m         # normalizamos a [0, 1)
 
    return result