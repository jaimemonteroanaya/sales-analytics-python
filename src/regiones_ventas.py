"""Comparativa de ventas por región.

Genera una imagen con:
  - Un panel por región con su evolución mensual (las demás regiones en gris de fondo).
  - Qué vende cada región (ingreso por categoría).
  - Por qué canal vende cada región (reparto en %).
  - Tasa de devolución y descuento medio de cada región frente a la media.

Uso:  python src/regiones_ventas.py
"""
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from analizadorventas import DATOS, FUENTES, GRAFICOS, TABLAS, AnalizadorVentas

RUTA_CSV = DATOS
RUTA_GRAFICO = GRAFICOS / "regiones_ventas.png"
RUTA_RESUMEN = TABLAS / "resumen_regiones.csv"

# Paleta
SUPERFICIE = "#fcfcfb"
TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
GRID = "#e4e3df"
GRIS = "#c9c8c3"
AZUL = "#2a78d6"
ROJO = "#e34948"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]  # orden fijo: azul, naranja, aqua
MESES = ["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]


def euros(x: float) -> str:
    if abs(x) >= 1e6:
        return f"{x / 1e6:.2f} M€".replace(".", ",")
    if abs(x) >= 1e3:
        return f"{x / 1e3:.0f} k€"
    return f"{x:.0f} €"


def pct(x: float) -> str:
    return f"{x:.1%}".replace(".", ",")


def estilo(ax, titulo: str = "", subtitulo: str = "") -> None:
    ax.set_facecolor(SUPERFICIE)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(GRID)
    ax.tick_params(colors=TEXTO_2, labelsize=9, length=0)
    if titulo:
        ax.set_title(titulo, loc="left", fontsize=12, fontweight="bold", color=TEXTO,
                     pad=22 if subtitulo else 8)
    if subtitulo:
        ax.text(0, 1.03, subtitulo, transform=ax.transAxes, fontsize=9, color=TEXTO_2)


def resumen_por_region(df):
    """Tabla con las métricas principales de cada región, ordenada por ingreso."""
    r = df.groupby("region").agg(
        pedidos=("order_id", "count"),
        unidades=("unidades", "sum"),
        ingreso_neto=("ingreso_neto", "sum"),
        ingreso_efectivo=("ingreso_efectivo", "sum"),
        descuento_medio=("descuento", "mean"),
        tasa_devolucion=("devuelto", lambda s: (s != "No").mean()),
    )
    r["cuota"] = r["ingreso_efectivo"] / r["ingreso_efectivo"].sum()
    r["ticket_medio"] = r["ingreso_efectivo"] / r["pedidos"]
    return r.sort_values("ingreso_efectivo", ascending=False)


def panel_evolucion(fig, rejilla, df, resumen) -> None:
    """Fila de paneles pequeños: uno por región, con la misma escala para poder comparar."""
    mensual = df.pivot_table(index="mes", columns="region", values="ingreso_efectivo",
                             aggfunc="sum", fill_value=0).reindex(range(1, 13), fill_value=0)
    regiones = list(resumen.index)
    sub = rejilla.subgridspec(1, len(regiones), wspace=0.08)
    tope = mensual.values.max() * 1.15

    primero = None
    for i, region in enumerate(regiones):
        ax = fig.add_subplot(sub[0, i], sharey=primero)
        primero = primero or ax
        for otra in regiones:
            if otra != region:
                ax.plot(mensual.index, mensual[otra], color=GRIS, linewidth=1, zorder=1)
        ax.fill_between(mensual.index, mensual[region], color=AZUL, alpha=0.12, zorder=2)
        ax.plot(mensual.index, mensual[region], color=AZUL, linewidth=2, zorder=3)

        mejor = mensual[region].idxmax()
        ax.plot(mejor, mensual.loc[mejor, region], "o", color=AZUL, markersize=7,
                markeredgecolor=SUPERFICIE, markeredgewidth=2, zorder=4)
        ax.annotate(euros(mensual.loc[mejor, region]), (mejor, mensual.loc[mejor, region]),
                    xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8, color=TEXTO)

        fila = resumen.loc[region]
        estilo(ax, region, f"{euros(fila['ingreso_efectivo'])} · {pct(fila['cuota'])} del total")
        ax.set_xticks(range(1, 13), MESES)
        ax.set_ylim(0, tope)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))
        if i > 0:
            ax.tick_params(labelleft=False)
            ax.spines["left"].set_visible(False)


def panel_categorias(ax, df, regiones) -> None:
    """Barras horizontales apiladas: ingreso de cada región repartido por categoría."""
    tabla = df.pivot_table(index="region", columns="categoria", values="ingreso_efectivo",
                           aggfunc="sum", fill_value=0).reindex(regiones)
    categorias = tabla.sum().sort_values(ascending=False).index
    izquierda = [0.0] * len(regiones)
    for color, cat in zip(SERIES, categorias):
        ax.barh(regiones, tabla[cat], left=izquierda, color=color, height=0.6,
                edgecolor=SUPERFICIE, linewidth=2, label=cat)
        izquierda = [a + b for a, b in zip(izquierda, tabla[cat])]
    for y, total in enumerate(izquierda):
        ax.text(total, y, "  " + euros(total), va="center", fontsize=9, color=TEXTO)

    ax.invert_yaxis()
    ax.set_xlim(0, max(izquierda) * 1.18)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.08))
    estilo(ax, "¿Qué vende cada región?", "Ingreso efectivo por categoría")


def panel_canales(ax, df, regiones) -> None:
    """Barras 100 %: qué porcentaje del ingreso de cada región entra por cada canal."""
    tabla = df.pivot_table(index="region", columns="canal", values="ingreso_efectivo",
                           aggfunc="sum", fill_value=0).reindex(regiones)
    tabla = tabla.div(tabla.sum(axis=1), axis=0)
    canales = tabla.mean().sort_values(ascending=False).index
    izquierda = [0.0] * len(regiones)
    for color, canal in zip(SERIES, canales):
        ax.barh(regiones, tabla[canal], left=izquierda, color=color, height=0.6,
                edgecolor=SUPERFICIE, linewidth=2, label=canal)
        for y, (x0, v) in enumerate(zip(izquierda, tabla[canal])):
            if v >= 0.08:
                ax.text(x0 + v / 2, y, f"{v:.0%}", ha="center", va="center",
                        fontsize=9, color="white", fontweight="bold")
        izquierda = [a + b for a, b in zip(izquierda, tabla[canal])]

    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.08))
    estilo(ax, "¿Por qué canal vende?", "Reparto del ingreso efectivo")


def panel_indicadores(ax, resumen, media_dev, media_desc) -> None:
    """Dot plot: tasa de devolución y descuento medio de cada región frente a la media."""
    regiones = list(resumen.index)
    for y, region in enumerate(regiones):
        fila = resumen.loc[region]
        dev, desc = fila["tasa_devolucion"], fila["descuento_medio"]
        ax.plot([desc, dev], [y, y], color=GRID, linewidth=2, zorder=1)
        ax.plot(desc, y, "o", color=SERIES[1], markersize=10, markeredgecolor=SUPERFICIE,
                markeredgewidth=2, zorder=3, label="Descuento" if y == 0 else None)
        color_dev = ROJO if dev > media_dev else AZUL
        ax.plot(dev, y, "o", color=color_dev, markersize=10, markeredgecolor=SUPERFICIE,
                markeredgewidth=2, zorder=3)
        ax.annotate(pct(dev), (dev, y), xytext=(9, 0), textcoords="offset points",
                    va="center", fontsize=9, color=TEXTO)
        ax.annotate(pct(desc), (desc, y), xytext=(-9, 0), textcoords="offset points",
                    va="center", ha="right", fontsize=9, color=TEXTO)

    ax.axvline(media_dev, color=TEXTO_2, linestyle="--", linewidth=1, zorder=0)
    ax.text(media_dev, -0.6, f"media devol. {pct(media_dev)}", ha="center", fontsize=8, color=TEXTO_2)
    ax.plot([], [], "o", color=AZUL, markersize=8, label="Devol. ≤ media")
    ax.plot([], [], "o", color=ROJO, markersize=8, label="Devol. > media")

    ax.set_yticks(range(len(regiones)), regiones)
    ax.set_ylim(len(regiones) - 0.5, -0.9)
    ax.set_xlim(0, max(resumen["tasa_devolucion"].max(), media_dev) * 1.3)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.08), ncol=3)
    estilo(ax, "Devoluciones y descuentos", "Porcentaje de pedidos devueltos · descuento medio aplicado")


def main() -> None:
    df = AnalizadorVentas(RUTA_CSV).leer_datos()
    df["mes"] = df["fecha"].dt.month

    resumen = resumen_por_region(df)
    regiones = list(resumen.index)
    media_dev = (df["devuelto"] != "No").mean()
    media_desc = df["descuento"].mean()

    print("\nResumen por región:")
    print(resumen.round(3).to_string())
    resumen.to_csv(RUTA_RESUMEN)
    print(f"\nResumen guardado en: {RUTA_RESUMEN}")

    plt.rcParams["font.family"] = FUENTES
    fig = plt.figure(figsize=(16, 11), facecolor=SUPERFICIE)
    fig.text(0.05, 0.955, "Ventas por región", fontsize=20, fontweight="bold", color=TEXTO)
    lider = resumen.iloc[0]
    ticket = f"{df['ingreso_efectivo'].sum() / len(df):,.0f} €".replace(",", ".")
    fig.text(0.05, 0.925,
             f"{regiones[0]} lidera con {euros(lider['ingreso_efectivo'])} ({pct(lider['cuota'])} del total) · "
             f"ticket medio global {ticket}",
             fontsize=11, color=TEXTO_2)

    rejilla = fig.add_gridspec(2, 3, left=0.06, right=0.97, top=0.85, bottom=0.11,
                               hspace=0.55, wspace=0.35, height_ratios=[1, 1.05])
    panel_evolucion(fig, rejilla[0, :], df, resumen)
    panel_categorias(fig.add_subplot(rejilla[1, 0]), df, regiones)
    panel_canales(fig.add_subplot(rejilla[1, 1]), df, regiones)
    panel_indicadores(fig.add_subplot(rejilla[1, 2]), resumen, media_dev, media_desc)

    fig.savefig(RUTA_GRAFICO, dpi=130, facecolor=SUPERFICIE)
    print(f"Gráfico guardado en: {RUTA_GRAFICO}")
    plt.show()


if __name__ == "__main__":
    main()
