# Interfaz grafica para la libreria pseudorandom_lib
#
# Permite al usuario:
#   - Ingresar semillas manualmente, desde .txt o desde .csv
#   - Seleccionar generadores y pruebas a ejecutar
#   - Editar parametros de cada generador individualmente
#   - Ver los resultados de las pruebas en pantalla
#   - Ver las graficas directamente en la interfaz
#
# Requiere: pip install matplotlib

import sys
import os
import math
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from generators.congruential      import linear_congruential
from generators.congruential_ext  import multiplicative_congruential, additive_congruential
from generators.middle_squares    import middle_squares_safe
from distributions.distributions  import uniform_from_ri, normal_from_ri
from validators.means_test        import means_test
from validators.variance_test     import variance_test
from validators.chi_square_test   import chi_square_test
from validators.ks_test           import ks_test
from validators.poker_test        import poker_test, POKER_NAMES
from validators.runs_test         import runs_test
from utils.seed_loader            import load_seeds


# ══════════════════════════════════════════════════════════════════════════════
# PALETA Y ESTILOS
# ══════════════════════════════════════════════════════════════════════════════

ALPHA = 0.05
N     = 10000

PRUEBAS_VALIDACION = ["Medias", "Varianza", "Chi-cuadrado", "K-S", "Poker", "Rachas"]
GRAFICA_A_PRUEBA = {
    "Medias": "Medias",
    "Varianza": "Varianza",
    "Chi-cuadrado": "Chi-cuadrado",
    "K-S": "K-S",
    "Poker": "Poker",
    "Rachas": "Rachas",
}

COLORES_GEN = {
    "Congruencial Lineal"        : "#2196F3",
    "Congruencial Multiplicativo": "#4CAF50",
    "Congruencial Aditivo"       : "#FF9800",
    "Cuadrados Medios"           : "#9C27B0",
}

COLORES_DIST = {
    "Uniforme U(a,b)"    : "#00BCD4",
    "Normal N(mu,sigma)" : "#F44336",
}

COLOR_OK   = "#43A047"
COLOR_FAIL = "#E53935"
COLOR_ESP  = "#546E7A"


# ══════════════════════════════════════════════════════════════════════════════
# PARAMETROS EDITABLES POR GENERADOR
# Formato: lista de tuplas (nombre_param, valor_default, tipo)
# tipo puede ser "int" o "float"
# ══════════════════════════════════════════════════════════════════════════════

PARAMS_POR_GENERADOR = {
    "Todos": [],
    "Congruencial Lineal": [
        ("a", "1664525",    "int"),
        ("c", "1013904223", "int"),
        ("g", "32",         "int"),
    ],
    "Congruencial Multiplicativo": [
        ("a", "69069", "int"),
        ("g", "32",    "int"),
    ],
    "Congruencial Aditivo": [
        ("k", "55", "int"),
        ("j", "24", "int"),
        ("g", "32", "int"),
    ],
    "Cuadrados Medios": [],
}

OPCIONES_DISTRIBUCION = [
    "Ninguna",
    "Uniforme U(a,b)",
    "Normal N(mu,sigma)",
    "Ambas (U + Normal)",
]

PARAMS_POR_DISTRIBUCION = {
    "Uniforme U(a,b)": [
        ("lower", "0.0", "float"),
        ("upper", "1.0", "float"),
    ],
    "Normal N(mu,sigma)": [
        ("mu",    "0.0", "float"),
        ("sigma", "1.0", "float"),
    ],
}


# ══════════════════════════════════════════════════════════════════════════════
# LOGICA DE GENERACION Y VALIDACION
# ══════════════════════════════════════════════════════════════════════════════

def generar_numeros(semilla, n=N, params=None, generador_sel="Todos"):
    """
    Genera numeros con todos los metodos y retorna un dict.

    Si generador_sel es 'Todos', cada generador usa sus propios defaults
    para evitar conflictos de namespace (el 'a' del lineal y el 'a' del
    multiplicativo son distintos).

    Si generador_sel es un generador especifico, params sobreescribe
    los defaults de ese generador unicamente.
    """
    p = params if (generador_sel != "Todos" and params) else {}

    semilla_mult = semilla if semilla % 2 != 0 else semilla + 1

    base_cm = str(abs(semilla) % 10000)
    if int(base_cm) == 0:
        base_cm = "1"
    if len(base_cm) < 4:
        base_cm = (base_cm * (4 // len(base_cm) + 1))[:4]
    semilla_cm = int(base_cm)
    nums_cm, completo, iter_deg = middle_squares_safe(
        seed=semilla_cm, n=n, digits=4)

    # defaults separados por generador para evitar conflictos de namespace
    lcg_a = int(p.get("a", 1664525))    if generador_sel == "Congruencial Lineal"         else 1664525
    lcg_c = int(p.get("c", 1013904223)) if generador_sel == "Congruencial Lineal"         else 1013904223
    lcg_g = int(p.get("g", 32))         if generador_sel == "Congruencial Lineal"         else 32

    mcg_a = int(p.get("a", 69069))      if generador_sel == "Congruencial Multiplicativo" else 69069
    mcg_g = int(p.get("g", 32))         if generador_sel == "Congruencial Multiplicativo" else 32

    acg_k = int(p.get("k", 55))         if generador_sel == "Congruencial Aditivo"        else 55
    acg_j = int(p.get("j", 24))         if generador_sel == "Congruencial Aditivo"        else 24
    acg_g = int(p.get("g", 32))         if generador_sel == "Congruencial Aditivo"        else 32

    return {
        "Congruencial Lineal"        : linear_congruential(
            seed=semilla, n=n, a=lcg_a, c=lcg_c, g=lcg_g),
        "Congruencial Multiplicativo": multiplicative_congruential(
            seed=semilla_mult, n=n, a=mcg_a, g=mcg_g),
        "Congruencial Aditivo"       : additive_congruential(
            seed=semilla, n=n, k=acg_k, j=acg_j, g=acg_g),
        "Cuadrados Medios"           : nums_cm if len(nums_cm) >= 50 else None,
    }, completo, iter_deg


def validar(nums):
    return validar_seleccion(nums, pruebas=None)


def validar_seleccion(nums, pruebas=None):
    """
    Ejecuta un subconjunto de pruebas sobre una lista de numeros en [0,1).

    Parametros:
        nums (list[float] | np.ndarray): numeros pseudoaleatorios en [0,1)
        pruebas (list[str] | None): nombres de pruebas. Si es None, ejecuta todas.

    Retorna:
        dict: nombre_prueba -> dict del validador (incluye 'passed')
    """
    pruebas = PRUEBAS_VALIDACION if pruebas is None else list(pruebas)

    res = {}
    if "Medias" in pruebas:
        res["Medias"] = means_test(nums, ALPHA)
    if "Varianza" in pruebas:
        res["Varianza"] = variance_test(nums, ALPHA)
    if "Chi-cuadrado" in pruebas:
        res["Chi-cuadrado"] = chi_square_test(nums, alpha=ALPHA)
    if "K-S" in pruebas:
        res["K-S"] = ks_test(nums, alpha=ALPHA)
    if "Poker" in pruebas:
        res["Poker"] = poker_test(nums, ALPHA)
    if "Rachas" in pruebas:
        res["Rachas"] = runs_test(nums, ALPHA)

    return res


# ══════════════════════════════════════════════════════════════════════════════
# GRAFICAS
# ══════════════════════════════════════════════════════════════════════════════

plt.rcParams.update({
    "figure.facecolor" : "white",
    "axes.facecolor"   : "#F8F9FA",
    "axes.grid"        : True,
    "grid.alpha"       : 0.4,
    "grid.linestyle"   : "--",
    "axes.spines.top"  : False,
    "axes.spines.right": False,
})

def _short_gen_name(nombre: str) -> str:
    """Nombre corto para ejes/ticks (evita solapes en ventanas pequeñas)."""
    mapping = {
        "Congruencial Lineal": "Cong. Lineal",
        "Congruencial Multiplicativo": "Cong. Mult.",
        "Congruencial Aditivo": "Cong. Adit.",
        "Cuadrados Medios": "Cuadrados\nMedios",
        "Uniforme U(a,b)": "Uniforme\nU(a,b)",
        "Normal N(mu,sigma)": "Normal\nN(μ,σ)",
    }
    return mapping.get(nombre, nombre)


def _tight_layout_with_title(fig, top=0.92, bottom=0.08, left=0.0, right=1.0):
    """tight_layout reservando espacio para suptitle/labels."""
    try:
        fig.tight_layout(rect=(left, bottom, right, top))
    except Exception:
        pass


def _fig_mensaje(texto):
    fig = plt.figure(figsize=(10, 3))
    ax = fig.add_subplot(111)
    ax.axis("off")
    ax.text(0.5, 0.5, texto, ha="center", va="center", fontsize=11, color=COLOR_ESP)
    fig.tight_layout()
    return fig


def fig_histogramas(generadores, params_por_gen=None):
    n_valid = {k: v for k, v in generadores.items() if v is not None and len(v) > 0}
    n_gen = len(n_valid)
    if n_gen == 0:
        fig = plt.figure(figsize=(10, 3))
        ax = fig.add_subplot(111)
        ax.axis("off")
        ax.text(0.5, 0.5, "Sin datos para graficar.",
                ha="center", va="center", fontsize=11, color=COLOR_ESP)
        fig.tight_layout()
        return fig
    cols = 3
    rows = math.ceil(n_gen / cols)
    # Con scroll en la GUI, podemos dar más espacio y evitar solapes.
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4.8 * rows))
    axes = np.array(axes).flatten()
    fig.suptitle("Histogramas de Frecuencia", fontsize=13, fontweight="bold")

    params_por_gen = params_por_gen or {}

    for idx, (nombre, nums) in enumerate(n_valid.items()):
        ax = axes[idx]
        color = COLORES_GEN.get(nombre, "#607D8B")
        k = max(10, round(1 + 3.322 * math.log10(len(nums))))
        ax.hist(nums, bins=k, density=True, color=color, alpha=0.75,
                edgecolor="white", linewidth=0.5)

        has_theory = False

        # Línea teórica U(0,1) para generadores base (Ri en [0,1))
        if min(nums) >= 0.0 and max(nums) <= 1.0:
            ax.axhline(1.0, color=COLOR_FAIL, linewidth=1.5,
                       linestyle="--", label="Teórica U(0,1)")
            has_theory = True
        ax.set_title(_short_gen_name(nombre), fontsize=9, fontweight="bold")
        ax.set_xlabel("Valor", fontsize=8)
        ax.set_ylabel("Densidad", fontsize=8)
        ax.tick_params(labelsize=7)
        if has_theory:
            ax.legend(fontsize=7, loc="best", framealpha=0.9)

    for idx in range(len(n_valid), len(axes)):
        axes[idx].set_visible(False)

    _tight_layout_with_title(fig, top=0.93, bottom=0.06)
    return fig


def fig_distribuciones(distribuciones, params_por_dist=None):
    """
    Histograma(s) para distribuciones aplicadas sobre Ri.

    Parametros:
        distribuciones (dict[str, dict[str, list[float]]]): dist -> (gen -> valores)
        params_por_dist (dict[str, dict] | None): parametros por distribucion

    Retorna:
        matplotlib.figure.Figure
    """
    params_por_dist = params_por_dist or {}

    # aplanar para subplots: (dist, gen, valores)
    items = []
    for dist_name, por_gen in (distribuciones or {}).items():
        for gen_name, valores in (por_gen or {}).items():
            if valores is None or len(valores) == 0:
                continue
            items.append((dist_name, gen_name, valores))

    if not items:
        return _fig_mensaje("No hay distribuciones para graficar.\nSelecciona una distribución y genera Ni.")

    cols = 2
    rows = math.ceil(len(items) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4.8 * rows))
    axes = np.array(axes).flatten()
    fig.suptitle("Distribuciones aplicadas sobre Ri", fontsize=13, fontweight="bold")

    for idx, (dist_name, gen_name, valores) in enumerate(items):
        ax = axes[idx]
        color = COLORES_DIST.get(dist_name, "#607D8B")
        k = max(10, round(1 + 3.322 * math.log10(len(valores))))
        ax.hist(valores, bins=k, density=True, color=color, alpha=0.75,
                edgecolor="white", linewidth=0.5)

        # teorica
        p = params_por_dist.get(dist_name, {})
        if dist_name == "Uniforme U(a,b)":
            try:
                lower = float(p.get("lower", 0.0))
                upper = float(p.get("upper", 1.0))
            except (TypeError, ValueError):
                lower, upper = 0.0, 1.0
            if upper > lower:
                dens = 1.0 / (upper - lower)
                ax.axhline(dens, color=COLOR_FAIL, linewidth=1.6, linestyle="--",
                           label=f"Teórica U({lower:g},{upper:g})")
                ax.set_xlim(lower, upper)
                ax.legend(fontsize=8, loc="best", framealpha=0.9)

        elif dist_name == "Normal N(mu,sigma)":
            try:
                mu = float(p.get("mu", 0.0))
                sigma = float(p.get("sigma", 1.0))
            except (TypeError, ValueError):
                mu, sigma = 0.0, 1.0
            if sigma > 0:
                x_min = min(min(valores), mu - 4 * sigma)
                x_max = max(max(valores), mu + 4 * sigma)
                x = np.linspace(x_min, x_max, 400)
                pdf = (1.0 / (sigma * math.sqrt(2.0 * math.pi))) * np.exp(
                    -0.5 * ((x - mu) / sigma) ** 2
                )
                ax.plot(x, pdf, color=COLOR_FAIL, linewidth=1.8,
                        linestyle="--", label=f"Teórica N({mu:g},{sigma:g})")
                ax.legend(fontsize=8, loc="best", framealpha=0.9)

        ax.set_title(f"{dist_name} | {_short_gen_name(gen_name)}", fontsize=9, fontweight="bold")
        ax.set_xlabel("Valor", fontsize=8)
        ax.set_ylabel("Densidad", fontsize=8)
        ax.tick_params(labelsize=7)

    for idx in range(len(items), len(axes)):
        axes[idx].set_visible(False)

    _tight_layout_with_title(fig, top=0.93, bottom=0.06)
    return fig


def fig_prueba_medias(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "Medias" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba de Medias no ejecutada.")
    nombres, medias, li_vals, ls_vals, estados = [], [], [], [], []
    for nombre, res in resultados_por_gen.items():
        r = res["Medias"]
        nombres.append(nombre)
        medias.append(r["mean"])
        li_vals.append(r["lower_bound"])
        ls_vals.append(r["upper_bound"])
        estados.append(r["passed"])

    fig, ax = plt.subplots(figsize=(10, 5.0))
    fig.suptitle("Prueba de Medias", fontsize=12, fontweight="bold")
    x = np.arange(len(nombres))
    colores = [COLOR_OK if e else COLOR_FAIL for e in estados]
    ax.bar(x, medias, color=colores, alpha=0.75, width=0.5, edgecolor="white")
    ax.axhline(0.5, color="#1565C0", linewidth=2, linestyle="-", label="Media teórica = 0.5")
    ax.axhspan(li_vals[0], ls_vals[0], alpha=0.12, color="#1565C0",
               label=f"IC 95%  [{li_vals[0]:.4f}, {ls_vals[0]:.4f}]")
    # Etiquetas sobre barras: offset relativo al rango para evitar solapes
    y_all = list(medias) + [0.5, li_vals[0], ls_vals[0]]
    y_min = min(y_all)
    y_max = max(y_all)
    y_rng = max(1e-9, y_max - y_min)
    offset = 0.03 * y_rng

    for i, (m, e) in enumerate(zip(medias, estados)):
        ax.text(i, m + offset, f"{m:.5f}", ha="center", va="bottom",
                fontsize=8, color=COLOR_OK if e else COLOR_FAIL, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([_short_gen_name(n) for n in nombres],
                       rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Media muestral", fontsize=9)
    # Dar espacio arriba y sacar la leyenda hacia la derecha (no "apachurra" en altura)
    ax.set_ylim(y_min - 0.08 * y_rng, y_max + 0.22 * y_rng)
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.02, 1.0),
              borderaxespad=0.0, frameon=False)
    _tight_layout_with_title(fig, top=0.92, bottom=0.18, right=0.78)
    return fig


def fig_prueba_varianza(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "Varianza" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba de Varianza no ejecutada.")
    nombres, varianzas, li_vals, ls_vals, estados = [], [], [], [], []
    for nombre, res in resultados_por_gen.items():
        r = res["Varianza"]
        nombres.append(nombre)
        varianzas.append(r["variance"])
        li_vals.append(r["lower_bound"])
        ls_vals.append(r["upper_bound"])
        estados.append(r["passed"])

    fig, ax = plt.subplots(figsize=(10, 5.0))
    fig.suptitle("Prueba de Varianza", fontsize=12, fontweight="bold")
    x = np.arange(len(nombres))
    colores = [COLOR_OK if e else COLOR_FAIL for e in estados]
    ax.bar(x, varianzas, color=colores, alpha=0.75, width=0.5, edgecolor="white")
    ax.axhline(1/12, color="#1565C0", linewidth=2, linestyle="-",
               label="Varianza teórica = 1/12")
    ax.axhspan(li_vals[0], ls_vals[0], alpha=0.12, color="#1565C0", label="IC 95%")
    y_all = list(varianzas) + [1/12, li_vals[0], ls_vals[0]]
    y_min = min(y_all)
    y_max = max(y_all)
    y_rng = max(1e-9, y_max - y_min)
    offset = 0.04 * y_rng

    for i, (v, e) in enumerate(zip(varianzas, estados)):
        ax.text(i, v + offset, f"{v:.5f}", ha="center", va="bottom",
                fontsize=8, color=COLOR_OK if e else COLOR_FAIL, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([_short_gen_name(n) for n in nombres],
                       rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Varianza muestral", fontsize=9)
    ax.set_ylim(y_min - 0.10 * y_rng, y_max + 0.28 * y_rng)
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.02, 1.0),
              borderaxespad=0.0, frameon=False)
    _tight_layout_with_title(fig, top=0.92, bottom=0.18, right=0.78)
    return fig


def fig_prueba_chi(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "Chi-cuadrado" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba Chi-cuadrado no ejecutada.")
    n_gen = len(resultados_por_gen)
    cols = 2
    rows = math.ceil(n_gen / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4.8 * rows))
    axes = np.array(axes).flatten()
    fig.suptitle("Prueba Chi-cuadrado — Fo vs Fe", fontsize=12, fontweight="bold")

    for idx, (nombre, res) in enumerate(resultados_por_gen.items()):
        ax = axes[idx]
        r = res["Chi-cuadrado"]
        k = r["k"]
        fo, fe = r["observed_freq"], r["expected_freq"]
        estado = "CUMPLE ✓" if r["passed"] else "NO CUMPLE ✗"
        color_t = COLOR_OK if r["passed"] else COLOR_FAIL

        x = np.arange(k)
        ax.bar(x - 0.2, fo, 0.35, color=COLORES_GEN.get(nombre, "#607D8B"),
               alpha=0.8, edgecolor="white", label=("Fo" if idx == 0 else None))
        ax.bar(x + 0.2, [fe]*k, 0.35, color=COLOR_ESP,
               alpha=0.6, edgecolor="white", label=("Fe" if idx == 0 else None))
        ax.set_title(
            f"{_short_gen_name(nombre)}\nχ²={r['chi2_calculated']:.2f}  crítico={r['chi2_critical']:.2f}  [{estado}]",
            fontsize=8, color=color_t, fontweight="bold")
        ax.set_xlabel("Intervalo", fontsize=7)
        ax.set_ylabel("Frec.", fontsize=7)
        ax.set_xticks(x)
        ax.set_xticklabels([f"I{i+1}" for i in range(k)], fontsize=6, rotation=45)
        # leyenda global (evita solapes por subplot)

    for idx in range(len(resultados_por_gen), len(axes)):
        axes[idx].set_visible(False)

    try:
        handles, labels = axes[0].get_legend_handles_labels()
        if handles:
            fig.legend(handles, labels, loc="lower center", ncol=2,
                       fontsize=8, frameon=False, bbox_to_anchor=(0.5, 0.02))
    except Exception:
        pass
    _tight_layout_with_title(fig, top=0.92, bottom=0.10)
    return fig


def fig_prueba_ks(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "K-S" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba K-S no ejecutada.")
    n_gen = len(resultados_por_gen)
    cols = 2
    rows = math.ceil(n_gen / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4.8 * rows))
    axes = np.array(axes).flatten()
    fig.suptitle("Prueba K-S — FEC Observada vs Teórica", fontsize=12, fontweight="bold")

    for idx, (nombre, res) in enumerate(resultados_por_gen.items()):
        ax = axes[idx]
        r = res["K-S"]
        estado = "CUMPLE ✓" if r["passed"] else "NO CUMPLE ✗"
        color_t = COLOR_OK if r["passed"] else COLOR_FAIL

        x_vals = [iv[1] for iv in r["intervals"]]
        ax.plot(x_vals, r["prop_expected"], color=COLOR_ESP, linewidth=2,
                linestyle="--", label="F(x) teórica")
        ax.plot(x_vals, r["prop_observed"], color=COLORES_GEN.get(nombre, "#607D8B"),
                linewidth=2, marker="o", markersize=3, label="FEC observada")

        max_idx = r["differences"].index(r["dmax"])
        ax.vlines(x_vals[max_idx], r["prop_expected"][max_idx],
                  r["prop_observed"][max_idx],
                  color=COLOR_FAIL, linewidth=2, linestyle=":",
                  label=f"DMAX={r['dmax']:.4f}")
        ax.set_title(
            f"{_short_gen_name(nombre)}\nDMAX={r['dmax']:.4f}  crítico={r['dmax_critical']:.4f}  [{estado}]",
            fontsize=8, color=color_t, fontweight="bold")
        ax.set_xlabel("x", fontsize=7)
        ax.set_ylabel("F(x)", fontsize=7)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.legend(fontsize=7, loc="lower right", framealpha=0.9)

    for idx in range(len(resultados_por_gen), len(axes)):
        axes[idx].set_visible(False)

    _tight_layout_with_title(fig, top=0.92, bottom=0.08)
    return fig


def fig_prueba_poker(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "Poker" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba de Poker no ejecutada.")
    cats = ["D", "O", "T", "K", "F", "P", "Q"]
    nombres_cortos = ["Dif", "Par", "2Par", "Ter", "Full", "Pok", "Quin"]
    n_gen = len(resultados_por_gen)
    cols = 2
    rows = math.ceil(n_gen / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4.8 * rows))
    axes = np.array(axes).flatten()
    fig.suptitle("Prueba de Poker — Manos Oi vs Ei", fontsize=12, fontweight="bold")

    for idx, (nombre, res) in enumerate(resultados_por_gen.items()):
        ax = axes[idx]
        r = res["Poker"]
        estado = "CUMPLE ✓" if r["passed"] else "NO CUMPLE ✗"
        color_t = COLOR_OK if r["passed"] else COLOR_FAIL

        oi = [r["observed"][c] for c in cats]
        ei = [r["expected"][c]  for c in cats]
        x = np.arange(len(cats))
        ax.bar(x - 0.2, oi, 0.35, color=COLORES_GEN.get(nombre, "#607D8B"),
               alpha=0.8, edgecolor="white", label=("Oi" if idx == 0 else None))
        ax.bar(x + 0.2, ei, 0.35, color=COLOR_ESP,
               alpha=0.6, edgecolor="white", label=("Ei" if idx == 0 else None))
        ax.set_title(
            f"{_short_gen_name(nombre)}\nχ²={r['chi2_calculated']:.2f}  crítico={r['chi2_critical']:.2f}  [{estado}]",
            fontsize=8, color=color_t, fontweight="bold")
        ax.set_xticks(x); ax.set_xticklabels(nombres_cortos, fontsize=8)
        ax.set_xlabel("Categoría", fontsize=7)
        ax.set_ylabel("Frec.", fontsize=7)
        # leyenda global (evita solapes por subplot)

    for idx in range(len(resultados_por_gen), len(axes)):
        axes[idx].set_visible(False)

    try:
        handles, labels = axes[0].get_legend_handles_labels()
        if handles:
            fig.legend(handles, labels, loc="lower center", ncol=2,
                       fontsize=8, frameon=False, bbox_to_anchor=(0.5, 0.02))
    except Exception:
        pass
    _tight_layout_with_title(fig, top=0.92, bottom=0.10)
    return fig


def fig_prueba_rachas(resultados_por_gen):
    resultados_por_gen = {k: v for k, v in resultados_por_gen.items() if "Rachas" in v}
    if not resultados_por_gen:
        return _fig_mensaje("Prueba de Rachas no ejecutada.")
    nombres, r_obs, mu_r_vals, z_vals, estados = [], [], [], [], []
    for nombre, res in resultados_por_gen.items():
        r = res["Rachas"]
        nombres.append(nombre)
        r_obs.append(r["total_runs"])
        mu_r_vals.append(r["mu_r"])
        z_vals.append(r["z_calculated"])
        estados.append(r["passed"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 4.8))
    fig.suptitle("Prueba de Rachas", fontsize=12, fontweight="bold")

    x = np.arange(len(nombres))
    colores = [COLOR_OK if e else COLOR_FAIL for e in estados]
    ax1.bar(x, r_obs, color=colores, alpha=0.75, width=0.5, edgecolor="white",
            label="R observadas")
    ax1.plot(x, mu_r_vals, "D--", color="#1565C0", markersize=6, label="μR esperada")
    ax1.set_xticks(x)
    ax1.set_xticklabels([_short_gen_name(n) for n in nombres],
                        rotation=25, ha="right", fontsize=8)
    ax1.set_ylabel("Rachas")
    ax1.set_title("Rachas obs. vs μR")
    ax1.legend(fontsize=8, loc="upper right", framealpha=0.9)

    z_c = 1.96
    colores_z = [COLOR_OK if e else COLOR_FAIL for e in estados]
    ax2.barh([_short_gen_name(n) for n in nombres], z_vals,
             color=colores_z, alpha=0.75, height=0.5, edgecolor="white")
    ax2.axvline( z_c, color=COLOR_FAIL, linewidth=1.5, linestyle="--",
                label=f"+Z crítico = {z_c}")
    ax2.axvline(-z_c, color=COLOR_FAIL, linewidth=1.5, linestyle="--")
    ax2.axvspan(-z_c, z_c, alpha=0.08, color="#1565C0", label="Zona aceptación")
    ax2.axvline(0, color="black", linewidth=0.8)
    for i, (z, e) in enumerate(zip(z_vals, estados)):
        ax2.text(z + (0.03 if z >= 0 else -0.03), i,
                 f"{z:.3f}", va="center",
                 ha="left" if z >= 0 else "right",
                 fontsize=8, color=COLOR_OK if e else COLOR_FAIL, fontweight="bold")
    ax2.set_xlabel("Z calculado")
    ax2.set_title("Estadístico Z")
    ax2.legend(fontsize=8, loc="lower right", framealpha=0.9)

    _tight_layout_with_title(fig, top=0.92, bottom=0.10)
    return fig


GRAFICAS_DISPONIBLES = {
    "Histogramas": fig_histogramas,
    "Medias"     : fig_prueba_medias,
    "Varianza"   : fig_prueba_varianza,
    "Chi-cuadrado": fig_prueba_chi,
    "K-S"        : fig_prueba_ks,
    "Poker"      : fig_prueba_poker,
    "Rachas"     : fig_prueba_rachas,
}


# ══════════════════════════════════════════════════════════════════════════════
# APLICACION PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("pseudorandom_lib — Generadores y Validadores")
        self._set_initial_geometry()

        self.semillas        = []
        self.semillas_activa = None
        self.generadores     = {}
        self.resultados      = {}
        self.fig_actual      = None
        self.canvas_fig      = None
        self.param_entries   = {}   # {key: (widget_entry, default_str)}
        self._ultimo_sel     = "Todos"
        self._ultimo_params  = {}

        self._build_ui()

    def _set_initial_geometry(self):
        """
        Configura un tamaño inicial que se adapte al tamaño de pantalla.
        En pantallas pequeñas o con escalado alto (125%/150%), el panel
        izquierdo es scrolleable para evitar que la interfaz se "corte".
        """
        try:
            self.root.update_idletasks()
            sw = int(self.root.winfo_screenwidth())
            sh = int(self.root.winfo_screenheight())
        except Exception:
            sw, sh = 1200, 780

        # margen aproximado para barra de tareas / dock
        margin_w = 80
        margin_h = 120

        target_w, target_h = 1400, 780
        avail_w = max(340, sw - margin_w)
        avail_h = max(480, sh - margin_h)

        w = min(target_w, avail_w)
        h = min(target_h, avail_h)

        # minsize no debe forzar una ventana mayor que la pantalla
        min_w = min(1050, avail_w)
        min_h = min(600, avail_h)
        self.root.minsize(max(340, min_w), max(480, min_h))

        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ── CONSTRUCCION DE LA INTERFAZ ──────────────────────────────────────────

    def _build_ui(self):
        frame_izq = self._build_left_panel_container(self.root)

        frame_mid = self._build_middle_panel_container(self.root)

        frame_der = tk.Frame(self.root)
        frame_der.pack(side="left", fill="both", expand=True)

        self._build_panel_izq(frame_izq)
        self._build_panel_der(frame_der)
        self._build_panel_mid(frame_mid)

    def _build_left_panel_container(self, parent):
        """
        Panel izquierdo scrolleable para pantallas con poca altura.
        Retorna el frame interno donde se agregan los widgets.
        """
        left_width = 300

        wrapper = tk.Frame(parent, width=left_width, bg="#F0F0F0")
        wrapper.pack(side="left", fill="y", padx=0, pady=0)
        wrapper.pack_propagate(False)

        canvas = tk.Canvas(wrapper, bg="#F0F0F0", highlightthickness=0, bd=0)
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg="#F0F0F0")
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_inner_configure(_event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_configure(event):
            canvas.itemconfigure(window_id, width=event.width)

        inner.bind("<Configure>", _on_inner_configure)
        canvas.bind("<Configure>", _on_canvas_configure)

        # scroll con rueda SOLO cuando el cursor está sobre el panel izquierdo
        def _on_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                canvas.yview_scroll(delta, "units")

        def _bind_wheel(_event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)

        def _unbind_wheel(_event):
            try:
                canvas.unbind_all("<MouseWheel>")
            except Exception:
                pass

        # usar wrapper para que el binding cubra tambien entries/radiobuttons dentro
        wrapper.bind("<Enter>", _bind_wheel)
        wrapper.bind("<Leave>", _unbind_wheel)

        return inner

    def _build_middle_panel_container(self, parent):
        """
        Panel derecho scrolleable (Generador, Distribución, Pruebas).
        Retorna el frame interno donde se agregan los widgets.
        """
        mid_width = 260

        wrapper = tk.Frame(parent, width=mid_width, bg="#F0F0F0")
        wrapper.pack(side="right", fill="y", padx=0, pady=0)
        wrapper.pack_propagate(False)

        # Línea separadora visual
        tk.Frame(wrapper, width=1, bg="#CCCCCC").pack(side="left", fill="y")

        canvas = tk.Canvas(wrapper, bg="#F0F0F0", highlightthickness=0, bd=0)
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg="#F0F0F0")
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_inner_configure(_event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_configure(event):
            canvas.itemconfigure(window_id, width=event.width)

        inner.bind("<Configure>", _on_inner_configure)
        canvas.bind("<Configure>", _on_canvas_configure)

        def _on_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                canvas.yview_scroll(delta, "units")

        def _bind_wheel(_event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)

        def _unbind_wheel(_event):
            try:
                canvas.unbind_all("<MouseWheel>")
            except Exception:
                pass

        wrapper.bind("<Enter>", _bind_wheel)
        wrapper.bind("<Leave>", _unbind_wheel)

        return inner

    def _lbl(self, parent, text, bold=False, size=12):
        return tk.Label(
            parent,
            text=text,
            font=("Segoe UI", size, "bold" if bold else "normal"),
            bg="#F0F0F0",
        )

    def _btn(self, parent, text, command, color=None):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color or "#1976D2",
            fg="white",
            relief="flat",
            padx=8,
            pady=4,
            font=("Segoe UI", 10),
        )

    def _sep(self, parent):
        """Linea separadora horizontal."""
        tk.Frame(parent, height=1, bg="#CCCCCC").pack(fill="x", padx=16, pady=8)

    def _build_panel_izq(self, parent):
        pad = {"padx": 16, "pady": 6}

        # ── TITULO ────────────────────────────────────────────────────────
        self._lbl(parent, "pseudorandom_lib", bold=True, size=14
                  ).pack(padx=16, pady=(18, 2))
        self._lbl(parent, "Generadores y Validadores", size=10
                  ).pack(padx=16, pady=(0, 12))

        # ── SEMILLA MANUAL ────────────────────────────────────────────────
        self._lbl(parent, "Semilla", bold=True).pack(**pad)

        frame_seed = tk.Frame(parent, bg="#F0F0F0")
        frame_seed.pack(fill="x", padx=16, pady=4)

        self.entry_seed = tk.Entry(frame_seed, width=18, font=("Segoe UI", 10))
        self.entry_seed.pack(side="left", padx=(0, 8))

        self._btn(frame_seed, "Usar", self._usar_semilla_manual,
                  "#1976D2").pack(side="left")

        # ── CARGAR DESDE ARCHIVO ──────────────────────────────────────────
        self._lbl(parent, "Cargar desde archivo", bold=True).pack(**pad)
        self._btn(parent, "Abrir .txt", self._cargar_txt,
                  "#388E3C").pack(fill="x", padx=16, pady=3)
        self._btn(parent, "Abrir .csv", self._cargar_csv,
                  "#388E3C").pack(fill="x", padx=16, pady=3)

        self.lbl_semillas = tk.Label(
            parent, text="Sin semillas cargadas",
            font=("Segoe UI", 9), fg="gray", bg="#F0F0F0")
        self.lbl_semillas.pack(padx=16, pady=(2, 4))

        # ── SELECTOR DE SEMILLA DEL ARCHIVO ──────────────────────────────
        self._lbl(parent, "Seleccionar semilla", bold=False, size=10
                  ).pack(padx=16, pady=(4, 2))

        self.var_semilla_sel = tk.StringVar(value="—")
        self.combo_semilla = ttk.Combobox(
            parent, textvariable=self.var_semilla_sel,
            values=["—"], state="readonly", font=("Segoe UI", 10))
        self.combo_semilla.bind("<<ComboboxSelected>>",
            lambda e: self._on_semilla_sel(self.var_semilla_sel.get()))
        self.combo_semilla.pack(fill="x", padx=16, pady=(0, 8))

        # ── N ────────────────────────────────────────────────────────────
        self._sep(parent)
        self._lbl(parent, "N (números a generar)", bold=True).pack(**pad)
        self.entry_n = tk.Entry(parent, font=("Segoe UI", 10))
        self.entry_n.insert(0, "10000")
        self.entry_n.pack(fill="x", padx=16, pady=4)

        # ── BOTON GENERAR ────────────────────────────────────────────────
        self._sep(parent)
        self._btn(parent, "Generar y Validar", self._ejecutar,
                  "#7B1FA2").pack(fill="x", padx=16, pady=6)

        # ── GUARDAR ──────────────────────────────────────────────────────
        self._sep(parent)
        self._btn(parent, "Guardar gráfica (PNG)", self._guardar_grafica,
                  "#455A64").pack(fill="x", padx=16, pady=4)

        # ── ESTADO ───────────────────────────────────────────────────────
        self.lbl_estado = tk.Label(
            parent, text="", fg="gray", bg="#F0F0F0",
            font=("Segoe UI", 9), wraplength=220)
        self.lbl_estado.pack(padx=16, pady=(4, 16))

    def _build_panel_mid(self, parent):
        """Panel central: Generador, Distribución, Pruebas, Selector de gráfica."""
        pad = {"padx": 16, "pady": 6}

        self._lbl(parent, "Configuración", bold=True, size=13
                  ).pack(padx=16, pady=(18, 12))

        # ── GENERADOR ────────────────────────────────────────────────────
        self._lbl(parent, "Generador", bold=True).pack(**pad)

        self.var_generador = tk.StringVar(value="Todos")
        self.combo_gen = ttk.Combobox(
            parent,
            textvariable=self.var_generador,
            values=list(PARAMS_POR_GENERADOR.keys()),
            state="readonly",
            font=("Segoe UI", 10),
        )
        self.combo_gen.bind("<<ComboboxSelected>>",
                            lambda e: self._on_generador_cambia())
        self.combo_gen.pack(fill="x", padx=16, pady=4)

        # ── PANEL DINAMICO DE PARAMETROS ─────────────────────────────────
        self.frame_params = tk.Frame(parent, bg="#F0F0F0")
        self.frame_params.pack(fill="x", padx=0, pady=0)
        self._rebuild_params("Todos")

        # ── DISTRIBUCIONES ───────────────────────────────────────────────
        self._sep(parent)
        self._lbl(parent, "Distribución (opcional)", bold=True).pack(**pad)

        self.var_distribucion = tk.StringVar(value="Ninguna")
        self.combo_dist = ttk.Combobox(
            parent,
            textvariable=self.var_distribucion,
            values=list(OPCIONES_DISTRIBUCION),
            state="readonly",
            font=("Segoe UI", 10),
        )
        self.combo_dist.bind("<<ComboboxSelected>>",
                             lambda _e: self._on_distribucion_cambia())
        self.combo_dist.pack(fill="x", padx=16, pady=4)

        self.frame_dist_params = tk.Frame(parent, bg="#F0F0F0")
        self.frame_dist_params.pack(fill="x", padx=0, pady=0)
        self._rebuild_dist_params("Ninguna")

        # ── PRUEBAS A EJECUTAR ───────────────────────────────────────────
        self._sep(parent)
        self._lbl(parent, "Pruebas de validación", bold=True).pack(**pad)

        self.var_pruebas = {p: tk.BooleanVar(value=True) for p in PRUEBAS_VALIDACION}

        frame_pruebas = tk.Frame(parent, bg="#F0F0F0")
        frame_pruebas.pack(fill="x", padx=16, pady=(2, 2))

        for p in PRUEBAS_VALIDACION:
            cb = tk.Checkbutton(
                frame_pruebas, text=p, variable=self.var_pruebas[p],
                command=self._on_pruebas_cambian,
                bg="#F0F0F0", font=("Segoe UI", 9)
            )
            cb.pack(anchor="w", padx=4, pady=1)

        frame_btns = tk.Frame(parent, bg="#F0F0F0")
        frame_btns.pack(fill="x", padx=16, pady=(2, 6))

        self._btn(frame_btns, "Todas", lambda: self._set_pruebas_all(True), "#455A64").pack(side="left", padx=(0, 6))
        self._btn(frame_btns, "Ninguna", lambda: self._set_pruebas_all(False), "#455A64").pack(side="left")

        # ── SELECTOR DE GRAFICA ──────────────────────────────────────────
        self._sep(parent)
        self._lbl(parent, "Gráfica a mostrar", bold=True).pack(**pad)

        self.var_grafica = tk.StringVar(value="Histogramas")
        self.rb_graficas = {}
        for nombre in GRAFICAS_DISPONIBLES:
            rb = tk.Radiobutton(parent, text=nombre,
                               variable=self.var_grafica, value=nombre,
                               command=self._mostrar_grafica_sel,
                               bg="#F0F0F0", font=("Segoe UI", 9))
            self.rb_graficas[nombre] = rb
            rb.pack(anchor="w", padx=20, pady=1)

        self._update_graficas_state()

    def _build_panel_der(self, parent):
        self.tabs = ttk.Notebook(parent)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        tab_graf    = tk.Frame(self.tabs)
        tab_dist    = tk.Frame(self.tabs)
        tab_results = tk.Frame(self.tabs)
        self.tabs.add(tab_graf,    text="Gráficas")
        self.tabs.add(tab_dist,    text="Distribuciones")
        self.tabs.add(tab_results, text="Resultados de las pruebas")

        self._build_graph_area(tab_graf)
        self._lbl(self.frame_canvas,
                  "Ingresa una semilla y presiona\n'Generar y Validar'",
                  size=13).place(relx=0.5, rely=0.5, anchor="center")

        self._build_dist_area(tab_dist)
        self._lbl(self.frame_dist_canvas,
                  "Selecciona una distribución\n(opcional) y genera números",
                  size=13).place(relx=0.5, rely=0.5, anchor="center")

        cols = ["Generador", "Medias", "Varianza", "Chi²", "K-S",
                "Poker", "Rachas", "Total"]
        frame_tree = tk.Frame(tab_results)
        frame_tree.pack(fill="both", expand=True, padx=8, pady=8)

        self.tree = ttk.Treeview(frame_tree, columns=cols,
                                  show="headings", height=16)
        for col in cols:
            self.tree.heading(col, text=col)
            w = 120 if col == "Generador" else 65
            self.tree.column(col, width=w, anchor="center")

        scroll_y = ttk.Scrollbar(frame_tree, orient="vertical",
                                  command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        style = ttk.Style()
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        self.tree.tag_configure("ok",   foreground=COLOR_OK)
        self.tree.tag_configure("fail", foreground=COLOR_FAIL)

    def _build_graph_area(self, parent):
        """
        Area de grafica scrolleable (vertical y horizontal).
        Permite usar figuras grandes sin que se corten o se solapen.
        """
        wrapper = tk.Frame(parent, bg="white")
        wrapper.pack(fill="both", expand=True)

        self.graph_canvas = tk.Canvas(wrapper, bg="white", highlightthickness=0, bd=0)
        self.graph_scroll_y = ttk.Scrollbar(wrapper, orient="vertical",
                                            command=self.graph_canvas.yview)
        self.graph_scroll_x = ttk.Scrollbar(wrapper, orient="horizontal",
                                            command=self.graph_canvas.xview)
        self.graph_canvas.configure(yscrollcommand=self.graph_scroll_y.set,
                                    xscrollcommand=self.graph_scroll_x.set)

        self.graph_scroll_y.pack(side="right", fill="y")
        self.graph_scroll_x.pack(side="bottom", fill="x")
        self.graph_canvas.pack(side="left", fill="both", expand=True)

        # frame interno donde se inserta el widget de matplotlib
        self.frame_canvas = tk.Frame(self.graph_canvas, bg="white")
        self._graph_window_id = self.graph_canvas.create_window(
            (0, 0), window=self.frame_canvas, anchor="nw"
        )

        def _on_inner_configure(_event):
            self.graph_canvas.configure(scrollregion=self.graph_canvas.bbox("all"))

        def _on_canvas_configure(_event):
            # no forzamos ancho: permite scroll horizontal cuando la figura es grande
            pass

        self.frame_canvas.bind("<Configure>", _on_inner_configure)
        self.graph_canvas.bind("<Configure>", _on_canvas_configure)

        # scroll con rueda dentro del area de grafica
        def _on_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                self.graph_canvas.yview_scroll(delta, "units")

        def _on_shift_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                self.graph_canvas.xview_scroll(delta, "units")

        def _bind_wheels(_event):
            self.graph_canvas.bind_all("<MouseWheel>", _on_mousewheel)
            self.graph_canvas.bind_all("<Shift-MouseWheel>", _on_shift_mousewheel)

        def _unbind_wheels(_event):
            try:
                self.graph_canvas.unbind_all("<MouseWheel>")
                self.graph_canvas.unbind_all("<Shift-MouseWheel>")
            except Exception:
                pass

        wrapper.bind("<Enter>", _bind_wheels)
        wrapper.bind("<Leave>", _unbind_wheels)

    def _build_dist_area(self, parent):
        """
        Area de distribuciones scrolleable (vertical y horizontal).
        Similar al area de 'Gráfica' pero separada en su propia pestaña.
        """
        wrapper = tk.Frame(parent, bg="white")
        wrapper.pack(fill="both", expand=True)

        self.dist_canvas = tk.Canvas(wrapper, bg="white", highlightthickness=0, bd=0)
        self.dist_scroll_y = ttk.Scrollbar(wrapper, orient="vertical",
                                           command=self.dist_canvas.yview)
        self.dist_scroll_x = ttk.Scrollbar(wrapper, orient="horizontal",
                                           command=self.dist_canvas.xview)
        self.dist_canvas.configure(yscrollcommand=self.dist_scroll_y.set,
                                   xscrollcommand=self.dist_scroll_x.set)

        self.dist_scroll_y.pack(side="right", fill="y")
        self.dist_scroll_x.pack(side="bottom", fill="x")
        self.dist_canvas.pack(side="left", fill="both", expand=True)

        self.frame_dist_canvas = tk.Frame(self.dist_canvas, bg="white")
        self._dist_window_id = self.dist_canvas.create_window(
            (0, 0), window=self.frame_dist_canvas, anchor="nw"
        )

        def _on_inner_configure(_event):
            self.dist_canvas.configure(scrollregion=self.dist_canvas.bbox("all"))

        self.frame_dist_canvas.bind("<Configure>", _on_inner_configure)

        def _on_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                self.dist_canvas.yview_scroll(delta, "units")

        def _on_shift_mousewheel(event):
            try:
                delta = int(-1 * (event.delta / 120))
            except Exception:
                delta = 0
            if delta:
                self.dist_canvas.xview_scroll(delta, "units")

        def _bind_wheels(_event):
            self.dist_canvas.bind_all("<MouseWheel>", _on_mousewheel)
            self.dist_canvas.bind_all("<Shift-MouseWheel>", _on_shift_mousewheel)

        def _unbind_wheels(_event):
            try:
                self.dist_canvas.unbind_all("<MouseWheel>")
                self.dist_canvas.unbind_all("<Shift-MouseWheel>")
            except Exception:
                pass

        wrapper.bind("<Enter>", _bind_wheels)
        wrapper.bind("<Leave>", _unbind_wheels)

    # ── PANEL DINAMICO DE PARAMETROS ─────────────────────────────────────

    def _on_generador_cambia(self, *_):
        """Callback al cambiar el combo de generador."""
        self._rebuild_params(self.var_generador.get())

    def _rebuild_params(self, generador):
        """
        Destruye los widgets del panel de parametros y crea los campos
        correspondientes al generador seleccionado.
        Cuando es 'Todos' o 'Cuadrados Medios' muestra solo una nota.
        """
        for widget in self.frame_params.winfo_children():
            widget.destroy()
        self.param_entries = {}

        params = PARAMS_POR_GENERADOR.get(generador, [])

        if not params:
            # nota discreta cuando no hay parametros editables
            if generador == "Todos":
                msg = "Modo 'Todos': se usan los valores\npor defecto de cada generador."
            else:
                msg = "Sin parámetros adicionales."
            tk.Label(self.frame_params, text=msg,
                     font=("Segoe UI", 8), fg="gray",
                     bg="#F0F0F0", justify="left").pack(padx=16, pady=(4, 8))
            return

        # encabezado
        tk.Label(self.frame_params,
                 text="Parámetros del generador",
                 font=("Segoe UI", 9, "bold"),
                 bg="#F0F0F0").pack(padx=16, pady=(8, 4))

        # un campo por cada parametro
        for key, default, tipo in params:
            row = tk.Frame(self.frame_params, bg="#F0F0F0")
            row.pack(fill="x", padx=16, pady=2)

            tk.Label(row, text=key, width=8, bg="#F0F0F0",
                     font=("Segoe UI", 9), anchor="w").pack(side="left")
            entry = tk.Entry(row, width=14, font=("Segoe UI", 9))
            entry.insert(0, default)
            entry.pack(side="right")
            self.param_entries[key] = (entry, default, tipo)

        # boton restaurar defaults
        self._btn(self.frame_params, "Restaurar defaults",
                  self._restaurar_defaults, "#78909C"
                  ).pack(fill="x", padx=16, pady=(6, 8))

    # â”€â”€ DISTRIBUCIONES (PARAMETROS) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _on_distribucion_cambia(self, *_):
        self._rebuild_dist_params(self.var_distribucion.get())

    def _rebuild_dist_params(self, seleccion):
        """Construye el panel de parámetros para la distribución seleccionada."""
        for widget in self.frame_dist_params.winfo_children():
            widget.destroy()
        self.dist_param_entries = {}

        if seleccion == "Ninguna":
            msg = "Sin distribución: se usan los Ri\noriginales del generador."
            tk.Label(self.frame_dist_params, text=msg,
                     font=("Segoe UI", 8), fg="gray",
                     bg="#F0F0F0", justify="left").pack(padx=16, pady=(4, 8))
            return

        dist_list = []
        if seleccion == "Ambas (U + Normal)":
            dist_list = ["Uniforme U(a,b)", "Normal N(mu,sigma)"]
        else:
            dist_list = [seleccion]

        for dist in dist_list:
            self.dist_param_entries[dist] = {}
            params = PARAMS_POR_DISTRIBUCION.get(dist, [])

            # encabezado
            tk.Label(self.frame_dist_params, text=dist,
                     font=("Segoe UI", 9, "bold"),
                     bg="#F0F0F0").pack(padx=16, pady=(8, 4), anchor="w")

            if dist == "Normal N(mu,sigma)":
                nota = "Metodo: inversa aprox. (Zi = Phi^-1(Ri))"
                tk.Label(self.frame_dist_params, text=nota,
                         font=("Segoe UI", 8), fg="gray",
                         bg="#F0F0F0", justify="left").pack(padx=16, pady=(0, 6), anchor="w")

            for key, default, tipo in params:
                row = tk.Frame(self.frame_dist_params, bg="#F0F0F0")
                row.pack(fill="x", padx=16, pady=2)

                tk.Label(row, text=key, width=8, bg="#F0F0F0",
                         font=("Segoe UI", 9), anchor="w").pack(side="left")
                entry = tk.Entry(row, width=14, font=("Segoe UI", 9))
                entry.insert(0, default)
                entry.pack(side="right")
                self.dist_param_entries[dist][key] = (entry, default, tipo)

    def _leer_dist_params(self):
        """
        Lee y convierte los valores del panel de distribuciones.

        Retorna:
            tuple: (dist_list, params_por_dist)
                - dist_list: lista de distribuciones activas (vacÃ­a si "Ninguna")
                - params_por_dist: dict dist -> dict de parÃ¡metros
        """
        seleccion = self.var_distribucion.get()
        if seleccion == "Ninguna":
            return [], {}

        if seleccion == "Ambas (U + Normal)":
            dist_list = ["Uniforme U(a,b)", "Normal N(mu,sigma)"]
        else:
            dist_list = [seleccion]

        params_por_dist = {}
        for dist in dist_list:
            params_por_dist[dist] = {}
            for key, (entry, default, tipo) in self.dist_param_entries.get(dist, {}).items():
                raw = entry.get().strip() or default
                try:
                    params_por_dist[dist][key] = int(raw) if tipo == "int" else float(raw)
                except ValueError:
                    raise ValueError(
                        f"El parÃ¡metro '{key}' de {dist} es invÃ¡lido: '{raw}'.")

        # validaciones
        if "Uniforme U(a,b)" in params_por_dist:
            lower = params_por_dist["Uniforme U(a,b)"].get("lower", 0.0)
            upper = params_por_dist["Uniforme U(a,b)"].get("upper", 1.0)
            if lower >= upper:
                raise ValueError("En Uniforme U(a,b): lower debe ser menor que upper.")
        if "Normal N(mu,sigma)" in params_por_dist:
            sigma = params_por_dist["Normal N(mu,sigma)"].get("sigma", 1.0)
            if sigma <= 0:
                raise ValueError("En Normal N(mu,sigma): sigma debe ser > 0.")

        return dist_list, params_por_dist

    def _restaurar_defaults(self):
        """Rellena todos los campos con sus valores por defecto."""
        for key, (entry, default, tipo) in self.param_entries.items():
            entry.delete(0, tk.END)
            entry.insert(0, default)

    def _leer_params(self):
        """
        Lee y convierte los valores del panel activo.
        Retorna dict {key: valor_numerico}.
        Lanza ValueError con mensaje claro si algo es invalido.
        """
        resultado = {}
        for key, (entry, default, tipo) in self.param_entries.items():
            raw = entry.get().strip() or default
            try:
                resultado[key] = int(raw) if tipo == "int" else float(raw)
            except ValueError:
                raise ValueError(
                    f"El parámetro '{key}' tiene un valor inválido: '{raw}'.\n"
                    f"Se esperaba un {'entero' if tipo == 'int' else 'número decimal'}.")

        # validaciones de dominio
        if "sigma" in resultado and resultado["sigma"] <= 0:
            raise ValueError("σ (sigma) debe ser estrictamente positivo (σ > 0).")
        if "lower" in resultado and "upper" in resultado:
            if resultado["lower"] >= resultado["upper"]:
                raise ValueError(
                    "El límite inferior (a) debe ser menor que el superior (b).")
        if "j" in resultado and "k" in resultado:
            if not (0 < resultado["j"] < resultado["k"]):
                raise ValueError("Los rezagos deben cumplir 0 < j < k.")
        if "g" in resultado and not (8 <= resultado["g"] <= 64):
            raise ValueError("El exponente g debe estar entre 8 y 64.")

        return resultado

    def _get_pruebas_seleccionadas(self):
        """Retorna lista de pruebas seleccionadas en el orden estandar."""
        if not hasattr(self, "var_pruebas") or not self.var_pruebas:
            return list(PRUEBAS_VALIDACION)
        return [p for p in PRUEBAS_VALIDACION if bool(self.var_pruebas[p].get())]

    def _set_pruebas_all(self, value: bool):
        """Marca o desmarca todas las pruebas."""
        if not hasattr(self, "var_pruebas") or not self.var_pruebas:
            return
        for p in PRUEBAS_VALIDACION:
            try:
                self.var_pruebas[p].set(bool(value))
            except Exception:
                pass
        self._on_pruebas_cambian()

    def _on_pruebas_cambian(self):
        """Callback: refresca la grafica si el usuario deshabilita una prueba activa."""
        pruebas = self._get_pruebas_seleccionadas()
        if not pruebas:
            self._set_estado("Selecciona al menos\nuna prueba.", "red")
            # evitar que quede seleccionado un plot que no aplica
            self.var_grafica.set("Histogramas")
            self._update_graficas_state()
            return

        self._update_graficas_state()

        # si la grafica seleccionada requiere una prueba que no esta marcada, volver a histogramas
        req = GRAFICA_A_PRUEBA.get(self.var_grafica.get())
        if req and req not in pruebas:
            self.var_grafica.set("Histogramas")
        self._mostrar_grafica_sel()
        self._mostrar_distribuciones()

    def _update_graficas_state(self):
        """Habilita/inhabilita opciones de grÃ¡fica segÃºn pruebas seleccionadas."""
        if not hasattr(self, "rb_graficas"):
            return
        pruebas = self._get_pruebas_seleccionadas()

        for nombre, widget in self.rb_graficas.items():
            enabled = True
            if nombre != "Histogramas":
                req = GRAFICA_A_PRUEBA.get(nombre)
                enabled = bool(req and (req in pruebas))

            try:
                widget.configure(state=tk.NORMAL if enabled else tk.DISABLED)
            except Exception:
                pass

    # ── LOGICA DE SEMILLAS ────────────────────────────────────────────────

    def _usar_semilla_manual(self):
        val = self.entry_seed.get().strip()
        try:
            s = int(val)
            if s < 0:
                raise ValueError
            self.semillas = [s]
            self._set_estado(f"Semilla manual: {s}", "green")
            self._actualizar_lbl_semillas()
        except ValueError:
            messagebox.showerror("Error", "Ingresa un número entero positivo.")

    def _cargar_txt(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo .txt",
            filetypes=[("Archivos de texto", "*.txt"), ("Todos", "*.*")])
        if ruta:
            self._cargar_archivo(ruta)

    def _cargar_csv(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo .csv",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos", "*.*")])
        if ruta:
            self._cargar_archivo(ruta)

    def _cargar_archivo(self, ruta):
        try:
            resultado = load_seeds(ruta)
            if resultado["valid"] == 0:
                messagebox.showwarning("Sin semillas",
                    f"No se encontraron semillas válidas en:\n{ruta}")
                return
            self.semillas = resultado["seeds"]
            self.entry_seed.delete(0, tk.END)
            self.entry_seed.insert(0, str(self.semillas[0]))
            self._actualizar_lbl_semillas()
            self._set_estado(
                f"Cargadas {resultado['valid']} semillas\n"
                f"{resultado['invalid']} entradas inválidas", "green")
        except Exception as e:
            messagebox.showerror("Error al cargar", str(e))

    def _actualizar_lbl_semillas(self):
        if not self.semillas:
            txt = "Sin semillas cargadas"
            opciones = ["—"]
        elif len(self.semillas) == 1:
            txt = "1 semilla cargada"
            opciones = [str(s) for s in self.semillas]
        else:
            txt = f"{len(self.semillas)} semillas cargadas"
            opciones = [str(s) for s in self.semillas]

        self.lbl_semillas.configure(text=txt)
        self.combo_semilla["values"] = opciones

        if opciones and opciones[0] != "—":
            self.var_semilla_sel.set(opciones[0])
            self._on_semilla_sel(opciones[0])

    def _on_semilla_sel(self, valor):
        if valor and valor != "—":
            self.entry_seed.delete(0, tk.END)
            self.entry_seed.insert(0, valor)
            try:
                self.semillas_activa = int(valor)
            except ValueError:
                pass

    # ── EJECUCION ─────────────────────────────────────────────────────────

    def _ejecutar(self):
        val_entry = self.entry_seed.get().strip()
        if val_entry:
            try:
                semilla_usar = int(val_entry)
                if semilla_usar < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "La semilla debe ser un entero positivo.")
                return
        elif self.semillas:
            semilla_usar = self.semillas[0]
        else:
            messagebox.showwarning("Sin semilla",
                "Ingresa una semilla o carga un archivo.")
            return

        try:
            n_val = int(self.entry_n.get().strip() or "10000")
            if n_val < 100:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "N debe ser un entero >= 100.")
            return

        pruebas_sel = self._get_pruebas_seleccionadas()
        if not pruebas_sel:
            messagebox.showwarning(
                "Sin pruebas",
                "Selecciona al menos una prueba de validación para ejecutar."
            )
            return

        self._set_estado(f"Generando con\nsemilla {semilla_usar}...", "gray")
        self.root.update()

        threading.Thread(target=self._run_backend,
                         args=(semilla_usar, n_val, pruebas_sel),
                         daemon=True).start()

    def _run_backend(self, semilla, n, pruebas_sel):
        try:
            sel = self.var_generador.get()
            self._ultimo_sel = sel
            self._ultimo_pruebas = list(pruebas_sel)

            # leer parametros del panel (vacio si es "Todos")
            try:
                params = self._leer_params()
                dist_list, params_por_dist = self._leer_dist_params()
            except ValueError as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Parámetro inválido", str(e)))
                self.root.after(0, lambda: self._set_estado(
                    "Error en parámetros.", "red"))
                return

            self._ultimo_params = params
            self._ultimo_dist = self.var_distribucion.get()
            self._ultimo_params_dist = params_por_dist

            generadores, completo, iter_deg = generar_numeros(
                semilla, n, params, generador_sel=sel)

            # si el usuario eligio un generador especifico, mostrar solo ese
            if sel != "Todos":
                generadores = {k: v for k, v in generadores.items() if k == sel}

            # validar solo los que producen valores en [0,1)
            validables = {k: v for k, v in generadores.items()
                          if v is not None and max(v) <= 1.0}

            resultados = {nombre: validar_seleccion(nums, pruebas=self._ultimo_pruebas)
                          for nombre, nums in validables.items()}

            # aplicar distribuciones sobre los Ri de cada generador (solo histogramas)
            distribuciones = {}
            for dist in dist_list:
                distribuciones[dist] = {}

            for nombre, nums in validables.items():
                if "Uniforme U(a,b)" in distribuciones:
                    p = params_por_dist.get("Uniforme U(a,b)", {})
                    distribuciones["Uniforme U(a,b)"][nombre] = uniform_from_ri(
                        nums, lower=float(p.get("lower", 0.0)), upper=float(p.get("upper", 1.0))
                    )
                if "Normal N(mu,sigma)" in distribuciones:
                    p = params_por_dist.get("Normal N(mu,sigma)", {})
                    distribuciones["Normal N(mu,sigma)"][nombre] = normal_from_ri(
                        nums, mu=float(p.get("mu", 0.0)), sigma=float(p.get("sigma", 1.0))
                    )

            self.generadores = generadores
            self.resultados  = resultados
            self.distribuciones = distribuciones

            self.root.after(0, self._actualizar_ui, completo, iter_deg)

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.root.after(0, lambda: self._set_estado("Error.", "red"))

    def _actualizar_ui(self, completo, iter_deg):
        for row in self.tree.get_children():
            self.tree.delete(row)

        pruebas_orden = list(PRUEBAS_VALIDACION)
        pruebas_sel = getattr(self, "_ultimo_pruebas", pruebas_orden)

        for nombre, res in self.resultados.items():
            valores = []
            total = 0
            for p in pruebas_orden:
                if p not in pruebas_sel:
                    valores.append("—")
                    continue
                if p not in res:
                    valores.append("—")
                    continue
                passed = bool(res[p].get("passed"))
                valores.append("✓" if passed else "✗")
                if passed:
                    total += 1
            tag = "ok" if total == len(pruebas_sel) else "fail"
            self.tree.insert("", "end",
                             values=[nombre] + valores + [f"{total}/{len(pruebas_sel)}"],
                             tags=(tag,))

        if not completo:
            self.tree.insert("", "end",
                             values=["Cuadrados Medios",
                                     f"Degeneró en iter {iter_deg}",
                                     "—", "—", "—", "—", "—", "N/A"],
                             tags=("fail",))

        self._mostrar_grafica_sel()
        self._mostrar_distribuciones()

        n_ok = sum(
            1 for res in self.resultados.values()
            if all((p in res) and bool(res[p].get("passed")) for p in pruebas_sel)
        )
        self._set_estado(
            f"Listo. {n_ok}/{len(self.resultados)} generadores\naprobaron {len(pruebas_sel)}/{len(pruebas_sel)} pruebas.",
            "green")

        self.tabs.select(0)

    def _mostrar_distribuciones(self):
        """Renderiza la pestaña de Distribuciones (histogramas)."""
        try:
            distribuciones = getattr(self, "distribuciones", {}) or {}
            params_por_dist = getattr(self, "_ultimo_params_dist", {}) or {}
        except Exception:
            distribuciones, params_por_dist = {}, {}

        fig = fig_distribuciones(distribuciones, params_por_dist)
        self._mostrar_fig_dist(fig)
        self.fig_dist_actual = fig

    def _mostrar_grafica_sel(self):
        if not self.generadores:
            return

        nombre_graf = self.var_grafica.get()
        func = GRAFICAS_DISPONIBLES[nombre_graf]

        # si el usuario no ejecutó la prueba asociada a la gráfica, volver a histogramas
        req = GRAFICA_A_PRUEBA.get(nombre_graf)
        pruebas_sel = getattr(self, "_ultimo_pruebas", list(PRUEBAS_VALIDACION))
        if req and req not in pruebas_sel:
            self._set_estado(
                "La prueba seleccionada no se ejecutó.\n"
                "Mostrando histogramas.", "red")
            nombre_graf = "Histogramas"
            func = GRAFICAS_DISPONIBLES["Histogramas"]
            self.var_grafica.set("Histogramas")

        if nombre_graf != "Histogramas" and not self.resultados:
            self._set_estado(
                "Este generador no produce\nvalores en [0,1).\n"
                "Solo disponible el histograma.", "red")
            nombre_graf = "Histogramas"
            func = GRAFICAS_DISPONIBLES["Histogramas"]
            self.var_grafica.set("Histogramas")

        if nombre_graf == "Histogramas":
            fig = func(self.generadores)
        else:
            fig = func(self.resultados)

        self._mostrar_fig(fig)
        self.fig_actual = fig

    def _mostrar_fig(self, fig):
        for widget in self.frame_canvas.winfo_children():
            widget.destroy()
        if self.canvas_fig:
            try:
                plt.close(self.fig_actual)
            except Exception:
                plt.close()

        canvas = FigureCanvasTkAgg(fig, master=self.frame_canvas)
        canvas.draw()
        w_px = int(fig.get_figwidth() * fig.get_dpi())
        h_px = int(fig.get_figheight() * fig.get_dpi())
        tk_w = canvas.get_tk_widget()
        try:
            tk_w.configure(width=w_px, height=h_px)
        except Exception:
            pass
        tk_w.pack(anchor="nw")
        self.canvas_fig = canvas
        try:
            # actualizar region de scroll y reset de vista
            self.graph_canvas.configure(scrollregion=self.graph_canvas.bbox("all"))
            self.graph_canvas.xview_moveto(0)
            self.graph_canvas.yview_moveto(0)
        except Exception:
            pass

    def _mostrar_fig_dist(self, fig):
        for widget in self.frame_dist_canvas.winfo_children():
            widget.destroy()
        if getattr(self, "canvas_dist_fig", None):
            try:
                plt.close(getattr(self, "fig_dist_actual", None))
            except Exception:
                plt.close()

        canvas = FigureCanvasTkAgg(fig, master=self.frame_dist_canvas)
        canvas.draw()
        w_px = int(fig.get_figwidth() * fig.get_dpi())
        h_px = int(fig.get_figheight() * fig.get_dpi())
        tk_w = canvas.get_tk_widget()
        try:
            tk_w.configure(width=w_px, height=h_px)
        except Exception:
            pass
        tk_w.pack(anchor="nw")
        self.canvas_dist_fig = canvas
        try:
            self.dist_canvas.configure(scrollregion=self.dist_canvas.bbox("all"))
            self.dist_canvas.xview_moveto(0)
            self.dist_canvas.yview_moveto(0)
        except Exception:
            pass

    # ── GUARDAR ───────────────────────────────────────────────────────────

    def _guardar_grafica(self):
        # decidir qué figura guardar según pestaña activa
        fig = None
        nombre_default = "grafica.png"
        try:
            pesta = self.tabs.tab(self.tabs.select(), "text")
        except Exception:
            pesta = "Gráfica"

        if "Distrib" in str(pesta):
            fig = getattr(self, "fig_dist_actual", None)
            nombre_default = "distribuciones.png"
        else:
            fig = getattr(self, "fig_actual", None)
            try:
                nombre_default = f"{self.var_grafica.get().lower().replace(' ', '_')}.png"
            except Exception:
                nombre_default = "grafica.png"

        if not fig:
            messagebox.showinfo("Sin gráfica", "Genera primero los números.")
            return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("PDF", "*.pdf")],
            initialfile=nombre_default)
        if ruta:
            fig.savefig(ruta, dpi=150, bbox_inches="tight")
            self._set_estado(f"Guardada:\n{os.path.basename(ruta)}", "green")

    # ── ESTADO ────────────────────────────────────────────────────────────

    def _set_estado(self, msg, color="gray"):
        colores_map = {"green": "#2E7D32", "red": "#C62828", "gray": "#616161"}
        c = colores_map.get(color, "#616161")
        self.lbl_estado.configure(text=msg, fg=c)

    # ── ARRANQUE ──────────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = App()
    app.run()