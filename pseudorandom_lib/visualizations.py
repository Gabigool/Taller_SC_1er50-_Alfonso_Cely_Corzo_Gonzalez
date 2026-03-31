# Modulo de visualizaciones para la libreria pseudorandom_lib
#
# Genera todas las graficas requeridas por el taller:
#   1. Histogramas de frecuencia por cada generador
#   2. Prueba de Medias       - media muestral vs intervalo de confianza
#   3. Prueba de Varianza     - varianza muestral vs intervalo de confianza
#   4. Prueba Chi-cuadrado    - frecuencias observadas vs esperadas
#   5. Prueba KS              - funcion empirica acumulada vs teorica
#   6. Prueba de Poker        - manos observadas vs esperadas
#   7. Prueba de Rachas       - rachas observadas vs esperadas
#
# Todas las graficas se guardan en la carpeta 'graficas/' como PNG de alta
# resolucion, ademas de mostrarse en pantalla si se ejecuta de forma interactiva.

import sys
import os
import math
import matplotlib
matplotlib.use('Agg')   # backend sin pantalla para garantizar compatibilidad
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# ─── GENERADORES ──────────────────────────────────────────────────────────────
from generators.congruential     import linear_congruential
from generators.congruential_ext import multiplicative_congruential, additive_congruential
from generators.middle_squares   import middle_squares_safe
from distributions.distributions import uniform_transform, normal_transform

# ─── VALIDADORES ──────────────────────────────────────────────────────────────
from validators.means_test      import means_test
from validators.variance_test   import variance_test
from validators.chi_square_test import chi_square_test
from validators.ks_test         import ks_test
from validators.poker_test      import poker_test, POKER_NAMES
from validators.runs_test       import runs_test


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURACION
# ══════════════════════════════════════════════════════════════════════════════

SEED  = 1773631134
N     = 10000        # N reducido para graficas mas rapidas y limpias
ALPHA = 0.05

OUTPUT_DIR = os.path.join(ROOT_DIR, "graficas")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# paleta de colores consistente en todo el modulo
COLORES = {
    "lineal"       : "#2196F3",   # azul
    "multiplicativo": "#4CAF50",  # verde
    "aditivo"      : "#FF9800",   # naranja
    "cuadrados"    : "#9C27B0",   # morado
    "uniforme"     : "#00BCD4",   # cyan
    "normal"       : "#F44336",   # rojo
    "esperado"     : "#546E7A",   # gris azulado
    "critico"      : "#E53935",   # rojo oscuro
    "aprobado"     : "#43A047",   # verde oscuro
    "rechazado"    : "#E53935",   # rojo oscuro
}

# estilo global
plt.rcParams.update({
    "figure.facecolor" : "white",
    "axes.facecolor"   : "#F8F9FA",
    "axes.grid"        : True,
    "grid.alpha"       : 0.4,
    "grid.linestyle"   : "--",
    "font.family"      : "DejaVu Sans",
    "axes.spines.top"  : False,
    "axes.spines.right": False,
})


# ══════════════════════════════════════════════════════════════════════════════
# UTILIDADES
# ══════════════════════════════════════════════════════════════════════════════

def _guardar(fig, nombre):
    """Guarda la figura en graficas/ y cierra para liberar memoria."""
    ruta = os.path.join(OUTPUT_DIR, nombre)
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Guardada: graficas/{nombre}")


def _estado(paso):
    """Retorna texto y color segun si la prueba paso o no."""
    if paso:
        return "CUMPLE", COLORES["aprobado"]
    return "NO CUMPLE", COLORES["rechazado"]


# ══════════════════════════════════════════════════════════════════════════════
# 1. HISTOGRAMAS DE FRECUENCIA POR GENERADOR
# ══════════════════════════════════════════════════════════════════════════════

def grafica_histogramas(generadores):
    """
    Genera un panel con un histograma por cada generador.
    Muestra la distribucion de los numeros generados vs la uniforme teorica.

    Parametros:
        generadores (dict): nombre -> lista de numeros
    """
    n_gen = len(generadores)
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()

    fig.suptitle(
        f"Histogramas de Frecuencia por Generador\n"
        f"(N={N:,}, semilla={SEED}, α={ALPHA})",
        fontsize=14, fontweight="bold", y=1.01
    )

    for idx, (nombre, nums) in enumerate(generadores.items()):
        ax = axes[idx]
        color = list(COLORES.values())[idx]

        k = max(10, round(1 + 3.322 * math.log10(len(nums))))
        ax.hist(nums, bins=k, density=True, color=color, alpha=0.75,
                edgecolor="white", linewidth=0.5, label="Frecuencia observada")

        # linea de la densidad uniforme teorica (= 1 para U[0,1))
        ax.axhline(y=1.0, color=COLORES["critico"], linewidth=2,
                   linestyle="--", label="Densidad teórica U(0,1)")

        # resultado de la prueba de medias como indicador
        res = means_test(nums, ALPHA)
        estado, color_estado = _estado(res["passed"])
        ax.set_title(f"{nombre}\nMedia={res['mean']:.4f}  [{estado}]",
                     fontsize=10, color=color_estado, fontweight="bold")
        ax.set_xlabel("Valor generado")
        ax.set_ylabel("Densidad")
        ax.set_xlim(0, 1)
        ax.legend(fontsize=8)

    # ocultar el subplot sobrante si hay menos de 6 generadores
    for idx in range(len(generadores), len(axes)):
        axes[idx].set_visible(False)

    fig.tight_layout()
    _guardar(fig, "01_histogramas_generadores.png")


# ══════════════════════════════════════════════════════════════════════════════
# 2. PRUEBA DE MEDIAS
# ══════════════════════════════════════════════════════════════════════════════

def grafica_medias(generadores):
    """
    Grafica la media muestral de cada generador junto con el intervalo
    de confianza al (1-alpha)%. Permite comparar visualmente todos los
    generadores de una vez.
    """
    nombres, medias, li_list, ls_list, estados = [], [], [], [], []

    for nombre, nums in generadores.items():
        res = means_test(nums, ALPHA)
        nombres.append(nombre)
        medias.append(res["mean"])
        li_list.append(res["lower_bound"])
        ls_list.append(res["upper_bound"])
        estados.append(res["passed"])

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.suptitle(
        f"Prueba de Medias — Media muestral vs Intervalo de Confianza\n"
        f"(N={N:,}, α={ALPHA}, IC al {int((1-ALPHA)*100)}%)",
        fontsize=13, fontweight="bold"
    )

    x = np.arange(len(nombres))
    colores_barras = [COLORES["aprobado"] if e else COLORES["rechazado"] for e in estados]

    # barras de las medias
    bars = ax.bar(x, medias, color=colores_barras, alpha=0.75,
                  edgecolor="white", linewidth=0.8, width=0.5, zorder=3)

    # intervalo de confianza como banda horizontal comun
    li_val = li_list[0]
    ls_val = ls_list[0]
    ax.axhline(y=0.5, color="#1565C0", linewidth=2,
               linestyle="-", label="Media teórica = 0.5", zorder=4)
    ax.axhspan(li_val, ls_val, alpha=0.15, color="#1565C0",
               label=f"IC [{li_val:.4f}, {ls_val:.4f}]")

    # etiquetas sobre cada barra
    for bar, media, estado in zip(bars, medias, estados):
        color_txt = COLORES["aprobado"] if estado else COLORES["rechazado"]
        etiqueta = "✓" if estado else "✗"
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.0002,
                f"{media:.5f} {etiqueta}", ha="center", va="bottom",
                fontsize=9, color=color_txt, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(nombres, rotation=15, ha="right", fontsize=10)
    ax.set_ylabel("Media muestral")
    ax.set_ylim(min(li_val * 0.98, min(medias) * 0.998),
                max(ls_val * 1.02, max(medias) * 1.002))
    ax.legend(fontsize=10)

    # leyenda de colores
    patch_ok  = mpatches.Patch(color=COLORES["aprobado"],  label="CUMPLE")
    patch_no  = mpatches.Patch(color=COLORES["rechazado"], label="NO CUMPLE")
    ax.legend(handles=[patch_ok, patch_no,
                       mpatches.Patch(color="#1565C0", alpha=0.3,
                                      label=f"IC {int((1-ALPHA)*100)}%")],
              loc="lower right", fontsize=9)

    fig.tight_layout()
    _guardar(fig, "02_prueba_medias.png")


# ══════════════════════════════════════════════════════════════════════════════
# 3. PRUEBA DE VARIANZA
# ══════════════════════════════════════════════════════════════════════════════

def grafica_varianza(generadores):
    """
    Grafica la varianza muestral de cada generador junto con el intervalo
    de confianza chi-cuadrado y la varianza teorica de U(0,1) = 1/12.
    """
    nombres, varianzas, li_list, ls_list, estados = [], [], [], [], []

    for nombre, nums in generadores.items():
        res = variance_test(nums, ALPHA)
        nombres.append(nombre)
        varianzas.append(res["variance"])
        li_list.append(res["lower_bound"])
        ls_list.append(res["upper_bound"])
        estados.append(res["passed"])

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.suptitle(
        f"Prueba de Varianza — Varianza muestral vs Intervalo de Confianza\n"
        f"(N={N:,}, α={ALPHA}, varianza teórica = 1/12 ≈ 0.0833)",
        fontsize=13, fontweight="bold"
    )

    x = np.arange(len(nombres))
    colores_barras = [COLORES["aprobado"] if e else COLORES["rechazado"] for e in estados]

    bars = ax.bar(x, varianzas, color=colores_barras, alpha=0.75,
                  edgecolor="white", linewidth=0.8, width=0.5, zorder=3)

    # varianza teorica y banda del IC
    var_teorica = 1/12
    li_val = li_list[0]
    ls_val = ls_list[0]
    ax.axhline(y=var_teorica, color="#1565C0", linewidth=2,
               linestyle="-", label=f"Varianza teórica = {var_teorica:.4f}", zorder=4)
    ax.axhspan(li_val, ls_val, alpha=0.15, color="#1565C0",
               label=f"IC [{li_val:.5f}, {ls_val:.5f}]")

    for bar, var, estado in zip(bars, varianzas, estados):
        color_txt = COLORES["aprobado"] if estado else COLORES["rechazado"]
        etiqueta = "✓" if estado else "✗"
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.00005,
                f"{var:.5f} {etiqueta}", ha="center", va="bottom",
                fontsize=9, color=color_txt, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(nombres, rotation=15, ha="right", fontsize=10)
    ax.set_ylabel("Varianza muestral")
    margin = (ls_val - li_val) * 2
    ax.set_ylim(li_val - margin, ls_val + margin)

    patch_ok = mpatches.Patch(color=COLORES["aprobado"],  label="CUMPLE")
    patch_no = mpatches.Patch(color=COLORES["rechazado"], label="NO CUMPLE")
    ax.legend(handles=[patch_ok, patch_no,
                       mpatches.Patch(color="#1565C0", alpha=0.3,
                                      label=f"IC {int((1-ALPHA)*100)}%")],
              loc="lower right", fontsize=9)

    fig.tight_layout()
    _guardar(fig, "03_prueba_varianza.png")


# ══════════════════════════════════════════════════════════════════════════════
# 4. PRUEBA CHI-CUADRADO
# ══════════════════════════════════════════════════════════════════════════════

def grafica_chi_cuadrado(generadores):
    """
    Para cada generador, grafica las frecuencias observadas vs esperadas
    por intervalo. Las barras en rojo indican intervalos con mayor desviacion.
    """
    n_gen = len(generadores)
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    axes = axes.flatten()

    fig.suptitle(
        f"Prueba Chi-cuadrado — Frecuencias Observadas vs Esperadas\n"
        f"(N={N:,}, α={ALPHA})",
        fontsize=14, fontweight="bold", y=1.01
    )

    for idx, (nombre, nums) in enumerate(generadores.items()):
        ax = axes[idx]
        res = chi_square_test(nums, alpha=ALPHA)
        k_used = res["k"]
        fo = res["observed_freq"]
        fe = res["expected_freq"]
        estado, color_estado = _estado(res["passed"])

        x = np.arange(k_used)
        width = 0.35

        # color por intervalo: rojo si la desviacion es grande
        desviaciones = [abs(fo[i] - fe) / fe for i in range(k_used)]
        umbral = np.percentile(desviaciones, 75)
        colores_fo = [COLORES["rechazado"] if d > umbral
                      else COLORES["lineal"] for d in desviaciones]

        ax.bar(x - width/2, fo, width, color=colores_fo, alpha=0.8,
               edgecolor="white", label="Fo (observada)")
        ax.bar(x + width/2, [fe]*k_used, width,
               color=COLORES["esperado"], alpha=0.6,
               edgecolor="white", label="Fe (esperada)")

        ax.set_title(
            f"{nombre}\n"
            f"χ²={res['chi2_calculated']:.2f}  crítico={res['chi2_critical']:.2f}"
            f"  [{estado}]",
            fontsize=9, color=color_estado, fontweight="bold"
        )
        ax.set_xlabel("Intervalo")
        ax.set_ylabel("Frecuencia")
        ax.set_xticks(x)
        ax.set_xticklabels([f"I{i+1}" for i in range(k_used)],
                           fontsize=7, rotation=45)
        ax.legend(fontsize=7)

    for idx in range(len(generadores), len(axes)):
        axes[idx].set_visible(False)

    fig.tight_layout()
    _guardar(fig, "04_prueba_chi_cuadrado.png")


# ══════════════════════════════════════════════════════════════════════════════
# 5. PRUEBA KOLMOGOROV-SMIRNOV
# ══════════════════════════════════════════════════════════════════════════════

def grafica_ks(generadores):
    """
    Para cada generador, grafica la funcion de distribucion empirica acumulada
    (FEC) vs la distribucion uniforme teorica, destacando la maxima diferencia D.
    """
    n_gen = len(generadores)
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    axes = axes.flatten()

    fig.suptitle(
        f"Prueba Kolmogorov-Smirnov — FEC Observada vs Teórica\n"
        f"(N={N:,}, α={ALPHA})",
        fontsize=14, fontweight="bold", y=1.01
    )

    for idx, (nombre, nums) in enumerate(generadores.items()):
        ax = axes[idx]
        res = ks_test(nums, alpha=ALPHA)
        estado, color_estado = _estado(res["passed"])

        x_vals = [iv[1] for iv in res["intervals"]]
        po = res["prop_observed"]
        pe = res["prop_expected"]
        diffs = res["differences"]
        max_idx = diffs.index(res["dmax"])

        ax.plot(x_vals, pe, color=COLORES["esperado"], linewidth=2,
                linestyle="--", label="F(x) teórica U(0,1)", zorder=3)
        ax.plot(x_vals, po, color=COLORES["lineal"], linewidth=2,
                marker="o", markersize=4, label="FEC observada", zorder=4)

        # marcar la maxima diferencia
        ax.annotate(
            f"D={res['dmax']:.4f}",
            xy=(x_vals[max_idx], po[max_idx]),
            xytext=(x_vals[max_idx] + 0.05, po[max_idx] - 0.05),
            arrowprops=dict(arrowstyle="->", color=COLORES["critico"]),
            fontsize=8, color=COLORES["critico"]
        )
        ax.vlines(x_vals[max_idx], pe[max_idx], po[max_idx],
                  color=COLORES["critico"], linewidth=2, linestyle=":",
                  label=f"DMAX={res['dmax']:.4f}")

        ax.set_title(
            f"{nombre}\n"
            f"DMAX={res['dmax']:.4f}  crítico={res['dmax_critical']:.4f}"
            f"  [{estado}]",
            fontsize=9, color=color_estado, fontweight="bold"
        )
        ax.set_xlabel("x")
        ax.set_ylabel("F(x) acumulada")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.legend(fontsize=7)

    for idx in range(len(generadores), len(axes)):
        axes[idx].set_visible(False)

    fig.tight_layout()
    _guardar(fig, "05_prueba_ks.png")


# ══════════════════════════════════════════════════════════════════════════════
# 6. PRUEBA DE POKER
# ══════════════════════════════════════════════════════════════════════════════

def grafica_poker(generadores):
    """
    Para cada generador, grafica las frecuencias observadas vs esperadas
    de cada categoria de mano de poker.
    """
    n_gen = len(generadores)
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    axes = axes.flatten()

    fig.suptitle(
        f"Prueba de Poker — Manos Observadas vs Esperadas\n"
        f"(N={N:,}, α={ALPHA})",
        fontsize=14, fontweight="bold", y=1.01
    )

    categorias = ["D", "O", "T", "K", "F", "P", "Q"]
    nombres_cortos = ["Dif", "Par", "2Par", "Ter", "Full", "Pok", "Quin"]

    for idx, (nombre, nums) in enumerate(generadores.items()):
        ax = axes[idx]
        res = poker_test(nums, ALPHA)
        estado, color_estado = _estado(res["passed"])

        oi_vals = [res["observed"][c] for c in categorias]
        ei_vals = [res["expected"][c]  for c in categorias]

        x = np.arange(len(categorias))
        width = 0.35

        # color por categoria: rojo si la desviacion es mayor al 5%
        colores_oi = []
        for c in categorias:
            oi = res["observed"][c]
            ei = res["expected"][c]
            if ei > 0 and abs(oi - ei) / ei > 0.05:
                colores_oi.append(COLORES["rechazado"])
            else:
                colores_oi.append(COLORES["aditivo"])

        ax.bar(x - width/2, oi_vals, width, color=colores_oi, alpha=0.8,
               edgecolor="white", label="Oi (observada)")
        ax.bar(x + width/2, ei_vals, width,
               color=COLORES["esperado"], alpha=0.6,
               edgecolor="white", label="Ei (esperada)")

        ax.set_title(
            f"{nombre}\n"
            f"χ²={res['chi2_calculated']:.2f}  crítico={res['chi2_critical']:.2f}"
            f"  [{estado}]",
            fontsize=9, color=color_estado, fontweight="bold"
        )
        ax.set_xlabel("Categoría")
        ax.set_ylabel("Frecuencia")
        ax.set_xticks(x)
        ax.set_xticklabels(nombres_cortos, fontsize=8)
        ax.legend(fontsize=7)

    for idx in range(len(generadores), len(axes)):
        axes[idx].set_visible(False)

    fig.tight_layout()
    _guardar(fig, "06_prueba_poker.png")


# ══════════════════════════════════════════════════════════════════════════════
# 7. PRUEBA DE RACHAS
# ══════════════════════════════════════════════════════════════════════════════

def grafica_rachas(generadores):
    """
    Para cada generador, grafica las rachas observadas vs la media esperada
    con su banda de confianza, y muestra el estadistico Z calculado.
    """
    nombres, r_obs, mu_r, z_calc, z_crit_list, estados = [], [], [], [], [], []

    for nombre, nums in generadores.items():
        try:
            res = runs_test(nums, ALPHA)
            nombres.append(nombre)
            r_obs.append(res["total_runs"])
            mu_r.append(res["mu_r"])
            z_calc.append(res["z_calculated"])
            z_crit_list.append(res["z_critical"])
            estados.append(res["passed"])
        except ZeroDivisionError:
            # ocurre cuando n+ o n- es 0 (todos los valores del mismo lado de la mediana)
            # tipico en Cuadrados Medios con pocas iteraciones o semillas degeneradas
            nombres.append(nombre)
            r_obs.append(0)
            mu_r.append(0)
            z_calc.append(0)
            z_crit_list.append(1.96)
            estados.append(False)
            print(f"  Advertencia: Rachas no calculable para {nombre} (var_R=0)")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(
        f"Prueba de Rachas — Rachas Observadas vs Esperadas\n"
        f"(N={N:,}, α={ALPHA})",
        fontsize=13, fontweight="bold"
    )

    # --- panel izquierdo: rachas observadas vs media esperada ---
    x = np.arange(len(nombres))
    colores_barras = [COLORES["aprobado"] if e else COLORES["rechazado"]
                      for e in estados]

    ax1.bar(x, r_obs, color=colores_barras, alpha=0.75,
            edgecolor="white", width=0.5, zorder=3, label="R observadas")

    # banda de +-2sigma alrededor de mu_R
    # se recalcula var_r de forma segura para cada generador
    for i, (mu_val, nums_i) in enumerate(
            zip(mu_r, list(generadores.values()))):
        try:
            res_item = runs_test(nums_i, ALPHA)
            var_r = res_item["var_r"]
            sigma = math.sqrt(var_r) if var_r > 0 else 0
        except ZeroDivisionError:
            sigma = 0
        if sigma > 0:
            ax1.errorbar(x[i], mu_val, yerr=2*sigma, fmt="D",
                         color="#1565C0", markersize=6, linewidth=2,
                         label="μR ± 2σ" if i == 0 else "")
        else:
            ax1.plot(x[i], mu_val, "D", color="#1565C0", markersize=6,
                     label="μR ± 2σ" if i == 0 else "")

    ax1.set_xticks(x)
    ax1.set_xticklabels(nombres, rotation=15, ha="right", fontsize=9)
    ax1.set_ylabel("Número de rachas")
    ax1.set_title("Rachas observadas vs μR esperada (± 2σ)")
    ax1.legend(fontsize=9)

    # --- panel derecho: estadistico Z por generador ---
    colores_z = [COLORES["aprobado"] if e else COLORES["rechazado"]
                 for e in estados]
    bars = ax2.barh(nombres, z_calc, color=colores_z, alpha=0.75,
                    edgecolor="white", height=0.5)

    z_c = z_crit_list[0]
    ax2.axvline(x= z_c, color=COLORES["critico"], linewidth=2,
                linestyle="--", label=f"+Z crítico = +{z_c:.2f}")
    ax2.axvline(x=-z_c, color=COLORES["critico"], linewidth=2,
                linestyle="--", label=f"-Z crítico = -{z_c:.2f}")
    ax2.axvspan(-z_c, z_c, alpha=0.1, color="#1565C0",
                label="Zona de aceptación")
    ax2.axvline(x=0, color="black", linewidth=1, linestyle="-")

    for bar, z, estado in zip(bars, z_calc, estados):
        etiqueta = "✓" if estado else "✗"
        color_txt = COLORES["aprobado"] if estado else COLORES["rechazado"]
        ax2.text(z + (0.05 if z >= 0 else -0.05),
                 bar.get_y() + bar.get_height()/2,
                 f"{z:.3f} {etiqueta}", va="center",
                 ha="left" if z >= 0 else "right",
                 fontsize=9, color=color_txt, fontweight="bold")

    ax2.set_xlabel("Estadístico Z")
    ax2.set_title("Estadístico Z calculado vs zona de aceptación")
    ax2.legend(fontsize=9)

    fig.tight_layout()
    _guardar(fig, "07_prueba_rachas.png")


# ══════════════════════════════════════════════════════════════════════════════
# 8. DISTRIBUCION NORMAL N(mu, sigma)
# ══════════════════════════════════════════════════════════════════════════════

def grafica_normal(nums_norm, nums_base):
    """
    Grafica especifica para el generador Normal N(μ, σ) (muestras).
    Muestra:
      - Histograma de Xi vs la curva teorica de densidad normal
      - Serie Xi vs indice (referencia visual de μ y σ)
    """
    # `nums_base` se mantiene por compatibilidad con llamadas previas.
    mu, sigma = 0.5, 0.15

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle(
        f"Generador Normal N(μ, σ) via inversa (aprox.)\n"
        f"Xi ~ N(μ={mu}, σ={sigma})",
        fontsize=12, fontweight="bold"
    )

    # --- panel izquierdo: histograma de Xi vs PDF teorica ---
    k = max(20, round(1 + 3.322 * math.log10(len(nums_norm))))
    ax1.hist(
        nums_norm, bins=k, density=True,
        color=COLORES["normal"], alpha=0.7,
        edgecolor="white", linewidth=0.5, label="Muestra Xi"
    )

    x_min = float(min(nums_norm))
    x_max = float(max(nums_norm))
    pad = 0.05 * (x_max - x_min) if x_max > x_min else 1.0
    x_curve = np.linspace(x_min - pad, x_max + pad, 400)
    y_curve = (1 / (math.sqrt(2 * math.pi) * sigma)) * np.exp(-0.5 * ((x_curve - mu) / sigma) ** 2)
    ax1.plot(x_curve, y_curve, color=COLORES["critico"], linewidth=2, label="PDF teórica")

    media_x = sum(nums_norm) / len(nums_norm)
    ax1.axvline(x=mu, color="#1565C0", linewidth=1.5, linestyle="--", label="μ teórica")
    ax1.axvline(x=media_x, color="#1565C0", linewidth=1.5, linestyle="-.", label=f"Media muestral = {media_x:.3f}")

    ax1.set_title("Histograma de Xi vs densidad normal", fontsize=10)
    ax1.set_xlabel("Xi")
    ax1.set_ylabel("Densidad")
    ax1.legend(fontsize=8)

    # --- panel derecho: serie Xi (primeros 2000) ---
    n_plot = min(2000, len(nums_norm))
    idx = np.arange(n_plot)
    ax2.plot(idx, nums_norm[:n_plot], color=COLORES["normal"], linewidth=1, alpha=0.85, label="Xi")
    ax2.axhline(mu, color="#1565C0", linewidth=1.5, linestyle="--", label="μ")
    ax2.axhline(mu + sigma, color=COLORES["critico"], linewidth=1.2, linestyle=":", label="μ ± σ")
    ax2.axhline(mu - sigma, color=COLORES["critico"], linewidth=1.2, linestyle=":")

    ax2.set_title("Serie Xi (primeros 2000)", fontsize=10)
    ax2.set_xlabel("Índice i")
    ax2.set_ylabel("Xi")
    ax2.legend(fontsize=8)

    fig.tight_layout()
    _guardar(fig, "08_generador_normal.png")


# ══════════════════════════════════════════════════════════════════════════════
# EJECUCION PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("  GENERANDO VISUALIZACIONES")
    print("=" * 60)
    print(f"  Semilla : {SEED}")
    print(f"  N       : {N:,}")
    print(f"  Alpha   : {ALPHA}")
    print(f"  Salida  : graficas/")
    print("=" * 60)

    # generar todos los numeros
    print("\n  Generando numeros pseudoaleatorios...")

    nums_lineal = linear_congruential(seed=SEED, n=N)
    nums_mult   = multiplicative_congruential(
                    seed=SEED if SEED % 2 != 0 else SEED + 1, n=N)
    nums_adit   = additive_congruential(seed=SEED, n=N)

    # Cuadrados Medios: buscar semilla que no degenere con N numeros
    SEED_CM = 1005   # semilla de 4 digitos que genera N sin degenerar
    nums_cm, completo, iter_deg = middle_squares_safe(seed=SEED_CM, n=N, digits=4)
    if completo:
        print(f"  Cuadrados Medios: semilla {SEED_CM} OK, {len(nums_cm)} numeros")
    else:
        print(f"  Cuadrados Medios: degeneracion en iter {iter_deg}, "
              f"usando {len(nums_cm)} numeros")

    nums_unif = uniform_transform(seed=SEED, n=N, lower=0.0, upper=1.0)
    nums_norm = normal_transform(seed=SEED, n=N, mu=0.5, sigma=0.15)

    # generadores validables: producen valores en [0,1)
    # se les aplican las 6 pruebas estadisticas de uniformidad
    generadores = {
        "Congruencial Lineal"        : nums_lineal,
        "Congruencial Multiplicativo": nums_mult,
        "Congruencial Aditivo"       : nums_adit,
        "Cuadrados Medios"           : nums_cm,
        "Uniforme U(0,1)"            : nums_unif,
    }

    # Normal N(μ,σ): produce valores en R (no en [0,1))
    # se incluye en histogramas pero NO es validable con las 6 pruebas de uniformidad
    generadores_dist = {"Normal N(μ,σ)": nums_norm}

    # todos juntos para histogramas
    generadores_todos = {**generadores, **generadores_dist}

    print(f"\n  Generadores validables ({len(generadores)}): {list(generadores.keys())}")
    print(f"  Generadores de dist.   ({len(generadores_dist)}): {list(generadores_dist.keys())}")

    # generar todas las graficas
    print("\n  Generando graficas...\n")

    print("  [1/8] Histogramas de frecuencia (6 generadores)...")
    grafica_histogramas(generadores_todos)

    print("  [2/8] Prueba de Medias (5 generadores validables)...")
    grafica_medias(generadores)

    print("  [3/8] Prueba de Varianza (5 generadores validables)...")
    grafica_varianza(generadores)

    print("  [4/8] Prueba Chi-cuadrado (5 generadores validables)...")
    grafica_chi_cuadrado(generadores)

    print("  [5/8] Prueba Kolmogorov-Smirnov (5 generadores validables)...")
    grafica_ks(generadores)

    print("  [6/8] Prueba de Poker (5 generadores validables)...")
    grafica_poker(generadores)

    print("  [7/8] Prueba de Rachas (5 generadores validables)...")
    grafica_rachas(generadores)

    print("  [8/8] Generador Normal N(μ,σ)...")
    grafica_normal(nums_norm, nums_lineal)

    print("\n" + "=" * 60)
    print(f"  Listo. Se generaron 8 graficas en graficas/")
    print("  - Graficas 1-7: los 5 generadores validables [0,1)")
    print("  - Grafica 8   : Normal N(μ,σ) con su visualizacion especifica")
    print("=" * 60 + "\n")
