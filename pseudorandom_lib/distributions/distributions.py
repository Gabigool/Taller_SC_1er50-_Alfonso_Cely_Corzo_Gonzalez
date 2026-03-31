# Generadores basados en transformaciones de distribucion uniforme
#
# ─── DISTRIBUCION UNIFORME U(a, b) ───────────────────────────────────────────
#
# Los generadores congruenciales producen numeros en [0, 1) ~ U(0,1).
# Para obtener U(a, b) se aplica la transformacion lineal:
#
#   Ni = a + (b - a) * Ri     donde Ri ~ U(0,1)
#
# Con a siendo el minimo y b siendo el maximo de la distribucion.
# Esta transformacion es exacta: si Ri es uniforme en [0,1),
# entonces Ni es uniforme en [a, b).
#
# ─── DISTRIBUCION NORMAL N(mu, sigma) via inversa (aprox.) ──────────────────
#
# Se generan Ri ~ U(0,1) con el congruencial lineal y se aplica una
# aproximacion racional de la inversa de la CDF normal estandar (probit):
#
#   Zi = Φ^{-1}(Ri)   ->   Zi ~ N(0,1)
#   Xi = mu + sigma * Zi   ->   Xi ~ N(mu, sigma)
#
# Restriccion critica: sigma > 0.

import math
from generators.congruential import linear_congruential


def uniform_from_ri(ri_list, lower=0.0, upper=1.0):
    """
    Aplica la transformacion lineal a una lista/array de Ri ~ U(0,1):

        Ni = lower + (upper - lower) * Ri

    Parametros:
        ri_list (Sequence[float]): valores Ri en [0,1)
        lower (float): limite inferior
        upper (float): limite superior (debe ser > lower)

    Retorna:
        list[float]: valores Ni en [lower, upper)

    Lanza:
        ValueError: si lower >= upper
    """
    if lower >= upper:
        raise ValueError(
            f"El limite inferior ({lower}) debe ser menor que el superior ({upper})."
        )
    return [lower + (upper - lower) * float(ri) for ri in ri_list]


def normal_from_ri(ri_list, mu=0.0, sigma=1.0):
    """
    Genera Xi ~ N(mu, sigma) aplicando una aproximacion de la inversa
    de la CDF normal estandar (probit) sobre Ri ~ U(0,1):

        Zi = Φ^{-1}(Ri)
        Xi = mu + sigma * Zi

    Parametros:
        ri_list (Sequence[float]): valores Ri en (0,1)
        mu (float): media
        sigma (float): desviacion estandar (debe ser > 0)

    Retorna:
        list[float]: muestras Xi

    Lanza:
        ValueError: si sigma <= 0
    """
    if sigma <= 0:
        raise ValueError(
            f"sigma debe ser estrictamente positivo (sigma > 0). "
            f"Se recibio sigma = {sigma}."
        )

    # Constantes de aproximacion racional (probit)
    c0, c1, c2 = 2.515517, 0.802853, 0.010328
    d1, d2, d3 = 1.432788, 0.189269, 0.001308

    values = []
    for ri in ri_list:
        ri = float(ri)

        # clamp por robustez numerica: evitar log(0) / log(1)
        if ri <= 0.0:
            ri = 1e-10
        elif ri >= 1.0:
            ri = 1.0 - 1e-10

        if ri <= 0.5:
            t = math.sqrt(-2.0 * math.log(ri))
            zi = -(t - (c0 + c1 * t + c2 * (t ** 2)) /
                   (1.0 + d1 * t + d2 * (t ** 2) + d3 * (t ** 3)))
        else:
            t = math.sqrt(-2.0 * math.log(1.0 - ri))
            zi = (t - (c0 + c1 * t + c2 * (t ** 2)) /
                  (1.0 + d1 * t + d2 * (t ** 2) + d3 * (t ** 3)))

        xi = mu + sigma * zi
        values.append(xi)

    return values


def uniform_transform(seed, n, lower=0.0, upper=1.0, a=1664525, c=1013904223, g=32):
    """
    Genera n numeros con distribucion U(lower, upper) aplicando la transformacion
    lineal Ni = lower + (upper - lower) * Ri sobre el congruencial lineal.

    Parametros:
        seed  (int)  : semilla para el generador base
        n     (int)  : cantidad de numeros a generar
        lower (float): limite inferior del intervalo (por defecto 0.0)
        upper (float): limite superior del intervalo (por defecto 1.0)
        a, c, g      : parametros del generador congruencial lineal base

    Retorna:
        list[float]: lista de n numeros Ni en [lower, upper)

    Lanza:
        ValueError: si lower >= upper
    """

    # generar Ri en [0, 1) con el congruencial lineal
    ri_list = linear_congruential(seed=seed, n=n, a=a, c=c, g=g)

    return uniform_from_ri(ri_list, lower=lower, upper=upper)


def normal_transform(seed, n, mu=0.0, sigma=1.0, a=1664525, c=1013904223, g=32):
    """
    Genera n valores con distribucion Normal N(mu, sigma) usando una
    aproximacion de la inversa de la CDF normal estandar (probit) sobre
    valores uniformes Ri ~ U(0,1) generados con el congruencial lineal:

        Zi = Φ^{-1}(Ri)
        Xi = mu + sigma * Zi

    Parametros:
        seed  (int)  : semilla para el generador congruencial base
        n     (int)  : cantidad de valores a generar
        mu    (float): media de la distribucion (por defecto 0.0)
        sigma (float): desviacion estandar, debe ser > 0 (por defecto 1.0)
        a, c, g      : parametros del generador congruencial lineal base

    Retorna:
        list[float]: lista de n valores con distribucion N(mu, sigma)

    Lanza:
        ValueError: si sigma <= 0
    """

    ri_list = linear_congruential(seed=seed, n=n, a=a, c=c, g=g)
    return normal_from_ri(ri_list, mu=mu, sigma=sigma)
