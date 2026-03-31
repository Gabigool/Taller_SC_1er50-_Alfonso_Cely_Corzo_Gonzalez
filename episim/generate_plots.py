"""
Genera todos los graficos requeridos para EpiSim:
  1. Curva epidemica (S,E,I,R) con banda IC 95%
  2. Histograma: distribucion de picos de infectados
  3. Histograma: total de infectados por simulacion
  4. Histograma: dia de control de la epidemia
  5. Comparacion escenarios con vs sin vacunacion
  6. Analisis de sensibilidad (grafico tornado)
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import math

from episim import (
    correr_simulaciones, estadisticas, curvas_promedio,
    analisis_sensibilidad, N_SIMULACIONES, N_POBLACION, DIAS
)

OUT = (Path(__file__).resolve().parent / "outputs").as_posix()
os.makedirs(OUT, exist_ok=True)

# Paleta profesional
COL = {
    "S": "#2196F3",   # azul
    "E": "#FF9800",   # naranja
    "I": "#F44336",   # rojo
    "R": "#4CAF50",   # verde
    "vac":   "#1976D2",
    "novac": "#D32F2F",
    "grid":  "#E0E0E0",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 9,
    "figure.dpi": 150,
})

# ── Ejecutar simulaciones ──────────────────────────────────────────────
print("Ejecutando simulaciones...")
res_vac,   t_vac   = correr_simulaciones(N_SIMULACIONES, vacunacion=True,  verbose=True)
res_novac, t_novac = correr_simulaciones(N_SIMULACIONES, vacunacion=False, verbose=True)

st_vac   = estadisticas(res_vac)
st_novac = estadisticas(res_novac)
cv_vac   = curvas_promedio(res_vac)
cv_novac = curvas_promedio(res_novac)
sens     = analisis_sensibilidad(res_novac)

dias_eje = list(range(DIAS + 1))
print("Generando graficos...")

# ════════════════════════════════════════════════════════════════════
# FIGURA 1 — Curva epidemica con IC 95% (CON vacunacion)
# ════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
fig.suptitle("Figura 1: Curvas epidemicas SEIR — 1.000 simulaciones (con vacunacion)",
             fontsize=12, fontweight="bold", y=1.01)

for ax, comp, label, color in zip(
        axes.flat,
        ["S", "E", "I", "R"],
        ["Susceptibles (S)", "Expuestos (E)", "Infectados (I)", "Recuperados (R)"],
        [COL["S"], COL["E"], COL["I"], COL["R"]]):

    c = cv_vac[comp]
    ax.fill_between(dias_eje, c["p025"], c["p975"],
                    alpha=0.25, color=color, label="IC 95%")
    ax.plot(dias_eje, c["mean"], color=color, linewidth=1.8, label="Promedio")
    ax.set_title(label)
    ax.set_xlabel("Dia")
    ax.set_ylabel("Individuos")
    ax.grid(True, color=COL["grid"], linewidth=0.6)
    ax.legend(loc="best")
    ax.set_xlim(0, DIAS)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

plt.tight_layout()
fig.savefig(f"{OUT}/figura1_curvas_epidemicas.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 1 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 2 — Curva de infectados: comparacion con vs sin vacunacion
# ════════════════════════════════════════════════════════════════════
fig, ax = plt.subplots(figsize=(11, 5))
fig.suptitle("Figura 2: Comparacion de infectados activos — con vs sin vacunacion",
             fontsize=12, fontweight="bold")

for cv, label, color in [
        (cv_vac,   "Con vacunacion",  COL["vac"]),
        (cv_novac, "Sin vacunacion",  COL["novac"])]:
    c = cv["I"]
    ax.fill_between(dias_eje, c["p025"], c["p975"], alpha=0.18, color=color)
    ax.plot(dias_eje, c["mean"], color=color, linewidth=2, label=f"{label} (promedio)")

ax.set_xlabel("Dia")
ax.set_ylabel("Infectados activos (I)")
ax.grid(True, color=COL["grid"], linewidth=0.6)
ax.legend()
ax.set_xlim(0, DIAS)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

# Anotaciones
pico_vac_dia   = int(st_vac["dia_pico_mean"])
pico_novac_dia = int(st_novac["dia_pico_mean"])
ax.axvline(pico_vac_dia,   color=COL["vac"],   linestyle="--", alpha=0.7,
           label=f"Pico vac. dia {pico_vac_dia}")
ax.axvline(pico_novac_dia, color=COL["novac"], linestyle="--", alpha=0.7,
           label=f"Pico sin vac. dia {pico_novac_dia}")
ax.legend()

plt.tight_layout()
fig.savefig(f"{OUT}/figura2_comparacion_vacunacion.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 2 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 3 — Histograma: pico de infectados (I_max)
# ════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle("Figura 3: Distribucion del pico de infectados en 1.000 simulaciones",
             fontsize=12, fontweight="bold")

for ax, res, st, label, color in [
        (axes[0], res_vac,   st_vac,   "Con vacunacion",  COL["vac"]),
        (axes[1], res_novac, st_novac, "Sin vacunacion",  COL["novac"])]:

    picos = [r["pico_I"] for r in res]
    ax.hist(picos, bins=40, color=color, edgecolor="white", alpha=0.85)
    ax.axvline(st["pico_mean"],   color="black", linewidth=1.5,
               linestyle="-",  label=f"Media = {st['pico_mean']:.0f}")
    ax.axvline(st["pico_median"], color="gray",  linewidth=1.5,
               linestyle="--", label=f"Mediana = {st['pico_median']:.0f}")
    ax.set_title(label)
    ax.set_xlabel("Pico de infectados activos")
    ax.set_ylabel("Frecuencia")
    ax.legend()
    ax.grid(True, color=COL["grid"], linewidth=0.6, axis="y")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

plt.tight_layout()
fig.savefig(f"{OUT}/figura3_distribucion_pico_infectados.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 3 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 4 — Histograma: total de infectados acumulados
# ════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle("Figura 4: Distribucion del total de infectados acumulados en 1.000 simulaciones",
             fontsize=12, fontweight="bold")

for ax, res, st, label, color in [
        (axes[0], res_vac,   st_vac,   "Con vacunacion",  COL["vac"]),
        (axes[1], res_novac, st_novac, "Sin vacunacion",  COL["novac"])]:

    totales = [r["total_infectados"] for r in res]
    ax.hist(totales, bins=40, color=color, edgecolor="white", alpha=0.85)
    ax.axvline(st["total_mean"],   color="black", linewidth=1.5,
               linestyle="-",  label=f"Media = {st['total_mean']:.0f}")
    ax.axvline(st["total_median"], color="gray",  linewidth=1.5,
               linestyle="--", label=f"Mediana = {st['total_median']:.0f}")
    ax.set_title(label)
    ax.set_xlabel("Total de infectados acumulados")
    ax.set_ylabel("Frecuencia")
    ax.legend()
    ax.grid(True, color=COL["grid"], linewidth=0.6, axis="y")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

plt.tight_layout()
fig.savefig(f"{OUT}/figura4_total_infectados.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 4 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 5 — Histograma: dia de control de la epidemia
# ════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle("Figura 5: Distribucion del dia de control de la epidemia (I < 1% N)",
             fontsize=12, fontweight="bold")

for ax, res, st, label, color in [
        (axes[0], res_vac,   st_vac,   "Con vacunacion",  COL["vac"]),
        (axes[1], res_novac, st_novac, "Sin vacunacion",  COL["novac"])]:

    controles = [r["dia_control"] for r in res]
    ax.hist(controles, bins=40, color=color, edgecolor="white", alpha=0.85)
    ax.axvline(st["control_mean"], color="black", linewidth=1.5,
               label=f"Media = {st['control_mean']:.1f} dias")
    ax.set_title(label)
    ax.set_xlabel("Dia de control")
    ax.set_ylabel("Frecuencia")
    ax.legend()
    ax.grid(True, color=COL["grid"], linewidth=0.6, axis="y")

plt.tight_layout()
fig.savefig(f"{OUT}/figura5_dia_control.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 5 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 6 — Analisis de sensibilidad (tornado chart)
# ════════════════════════════════════════════════════════════════════
fig, ax = plt.subplots(figsize=(9, 5))
fig.suptitle("Figura 6: Analisis de sensibilidad — correlacion de Spearman\n"
             "con el total de infectados (sin vacunacion)",
             fontsize=12, fontweight="bold")

labels_map = {
    "beta":     "Tasa de contacto (beta)",
    "p_base":   "Prob. transmision (p)",
    "inc_dias": "Periodo incubacion (sigma-1)",
    "inf_dias": "Periodo infeccioso (gamma-1)",
}

items = sorted(sens.items(), key=lambda x: abs(x[1]))
nombres  = [labels_map[k] for k, _ in items]
valores  = [v for _, v in items]
colors   = [COL["novac"] if v > 0 else COL["vac"] for v in valores]

bars = ax.barh(nombres, valores, color=colors, edgecolor="white", height=0.55)
ax.axvline(0, color="black", linewidth=0.8)
ax.set_xlabel("Correlacion de Spearman con total de infectados")
ax.grid(True, color=COL["grid"], linewidth=0.6, axis="x")

for bar, val in zip(bars, valores):
    ax.text(val + (0.01 if val >= 0 else -0.01), bar.get_y() + bar.get_height()/2,
            f"{val:.3f}", va="center", ha="left" if val >= 0 else "right", fontsize=9)

patch_pos = mpatches.Patch(color=COL["novac"], label="Correlacion positiva")
patch_neg = mpatches.Patch(color=COL["vac"],   label="Correlacion negativa")
ax.legend(handles=[patch_pos, patch_neg], loc="lower right")

plt.tight_layout()
fig.savefig(f"{OUT}/figura6_sensibilidad_tornado.png", bbox_inches="tight")
plt.close(fig)
print("  Figura 6 guardada")

# ════════════════════════════════════════════════════════════════════
# FIGURA 7 — Tabla de estadisticas descriptivas
# ════════════════════════════════════════════════════════════════════
fig, ax = plt.subplots(figsize=(12, 4))
ax.axis("off")
fig.suptitle("Tabla 1: Estadisticas descriptivas por escenario — 1.000 simulaciones",
             fontsize=12, fontweight="bold")

col_headers = ["Metrica", "Con vacunacion", "Sin vacunacion", "Reduccion (%)"]
metrics = [
    ("Pico medio de I",            st_vac["pico_mean"],    st_novac["pico_mean"]),
    ("Desv. std pico I",           st_vac["pico_std"],     st_novac["pico_std"]),
    ("Dia pico medio",             st_vac["dia_pico_mean"],st_novac["dia_pico_mean"]),
    ("Total infectados medio",     st_vac["total_mean"],   st_novac["total_mean"]),
    ("Total infectados std",       st_vac["total_std"],    st_novac["total_std"]),
    ("Dia control medio (dias)",   st_vac["control_mean"], st_novac["control_mean"]),
]

rows = []
for nombre, v_vac, v_novac in metrics:
    if v_novac != 0:
        reduccion = (v_novac - v_vac) / v_novac * 100
    else:
        reduccion = 0.0
    rows.append([nombre, f"{v_vac:,.2f}", f"{v_novac:,.2f}", f"{reduccion:.1f}%"])

table = ax.table(
    cellText=rows,
    colLabels=col_headers,
    cellLoc="center",
    loc="center",
    bbox=[0, 0, 1, 1],
)
table.auto_set_font_size(False)
table.set_fontsize(9)

for (row, col), cell in table.get_celld().items():
    if row == 0:
        cell.set_facecolor("#37474F")
        cell.set_text_props(color="white", fontweight="bold")
    elif row % 2 == 0:
        cell.set_facecolor("#F5F5F5")
    cell.set_edgecolor("#BDBDBD")

plt.tight_layout()
fig.savefig(f"{OUT}/tabla1_estadisticas_descriptivas.png", bbox_inches="tight")
plt.close(fig)
print("  Tabla 1 guardada")

# ════════════════════════════════════════════════════════════════════
# Imprimir resumen en consola
# ════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("  RESUMEN ESTADISTICO FINAL")
print("=" * 60)
print(f"\n  {'Metrica':<30} {'Con vac':>12} {'Sin vac':>12}")
print("  " + "-" * 56)
for nombre, v_vac, v_novac in metrics:
    print(f"  {nombre:<30} {v_vac:>12,.1f} {v_novac:>12,.1f}")

print("\n  SENSIBILIDAD (Spearman r con total infectados):")
for k, v in sorted(sens.items(), key=lambda x: -abs(x[1])):
    bar = "#" * int(abs(v) * 30)
    print(f"    {labels_map[k]:<35} {v:+.4f}  {bar}")

print(f"\n  Tiempo total de simulacion:")
print(f"    Con vacunacion:    {t_vac:.2f}s")
print(f"    Sin vacunacion:    {t_novac:.2f}s")
print(f"    Total:             {t_vac + t_novac:.2f}s")
print("\n  Graficos guardados en:", OUT)
print("=" * 60)
