# Generador de numeros pseudoaleatorios por el metodo de Cuadrados Medios
# Propuesto por John von Neumann en 1946.
#
# Procedimiento:
#   1. Tomar la semilla x_0 de d digitos
#   2. Elevar al cuadrado: x_0^2 (resultado de hasta 2d digitos, rellenar con ceros a la izquierda si es necesario)
#   3. Extraer los d digitos centrales -> ese es x_1
#   4. Normalizar: r_i = x_i / 10^d
#   5. Repetir desde el paso 2
#
# Limitaciones conocidas:
#   - Periodo corto: puede degenerar rapidamente si los digitos del medio son cero
#   - Algunos ciclos entran en bucle en 0 (estado absorbente)
#   - No apto para simulaciones largas; se incluye por su valor pedagogico
#
# Ejemplo con d=4, seed=1234:
#   x0 = 1234  ->  1234^2 = 01522756  ->  digitos del medio = 5227  ->  r1 = 0.5227
#   x1 = 5227  ->  5227^2 = 27321529  ->  digitos del medio = 3215  ->  r2 = 0.3215


def middle_squares(seed, n, digits=4):
    """
    Genera n numeros pseudoaleatorios usando el metodo de Cuadrados Medios.

    Parametros:
        seed   (int): semilla inicial (debe tener exactamente 'digits' digitos)
        n      (int): cantidad de numeros a generar
        digits (int): cantidad de digitos a usar (por defecto 4)

    Retorna:
        list[float]: lista de n numeros en el rango [0, 1)

    Notas:
        - Si la secuencia degenera a 0, se lanzara un ValueError
        - Se recomienda usar semillas de 4 digitos para mejor comportamiento
    """

    divisor = 10 ** digits        # 10^d para normalizar (ej: 10000 para d=4)
    start   = digits // 2         # indice de inicio para extraer digitos del medio
    end     = start + digits      # indice de fin

    numbers = []
    x = seed

    for i in range(n):
        # elevar al cuadrado y convertir a string con padding de ceros a la izquierda
        # necesitamos 2*digits caracteres para el cuadrado
        squared_str = str(x * x).zfill(2 * digits)

        # extraer los digitos del medio
        middle_str = squared_str[start:end]
        x = int(middle_str)

        # verificar degeneracion: si x llega a 0 la secuencia queda atrapada
        if x == 0:
            raise ValueError(
                f"La secuencia degenero a 0 en la iteracion {i + 1}. "
                f"Intente con otra semilla."
            )

        # normalizar al intervalo [0, 1)
        ri = x / divisor
        numbers.append(ri)

    return numbers


def middle_squares_safe(seed, n, digits=4):
    """
    Version segura del generador de Cuadrados Medios.
    Si la secuencia degenera, retorna los numeros generados hasta ese punto
    junto con una advertencia, en lugar de lanzar una excepcion.

    Parametros:
        seed   (int): semilla inicial
        n      (int): cantidad de numeros a generar
        digits (int): cantidad de digitos (por defecto 4)

    Retorna:
        tuple: (list[float], bool, int)
            - lista de numeros generados (puede ser menor que n)
            - True si se completo sin degeneracion, False si degenero
            - iteracion en que degenero (-1 si no degenero)
    """

    divisor = 10 ** digits
    start   = digits // 2
    end     = start + digits

    numbers = []
    x = seed

    for i in range(n):
        squared_str = str(x * x).zfill(2 * digits)
        middle_str  = squared_str[start:end]
        x = int(middle_str)

        if x == 0:
            return numbers, False, i + 1   # degenero en la iteracion i+1

        ri = x / divisor
        numbers.append(ri)

    return numbers, True, -1   # se completo sin degeneracion