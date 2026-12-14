"""Dashboard de ventas: una sola imagen con KPIs y cuatro vistas de los datos.

Reutiliza AnalizadorVentas para cargar y limpiar el CSV.
Uso:  python src/dashboard_ventas.py
"""
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.colors import LinearSegmentedColormap

from analizadorventas import DATOS, FUENTES, GRAFICOS, AnalizadorVentas

RUTA_CSV = DATOS
RUTA_SALIDA = GRAFICOS / "dashboard_ventas.png"

# Paleta
SUPERFICIE = "#fcfcfb"
TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
GRID = "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]  # azul, naranja, aqua (en este orden, fijo)
AZUL = "#2a78d6"
ROJO = "#e34948"
GRIS = "#a8a7a2"
SECUENCIAL = LinearSegmentedColormap.from_list(
    "azul", ["#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#184f95", "#0d366b"]
)
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def euros(x: float) -> str:
    """Formatea cantidades grandes de forma compacta: 1,2 M€ / 350 k€."""
    if abs(x) >= 1e6:
        return f"{x / 1e6:.2f} M€".replace(".", ",")
    if abs(x) >= 1e3:
        return f"{x / 1e3:.0f} k€"
    return f"{x:.0f} €"


def estilo_ejes(ax, titulo: str, subtitulo: str = "") -> None:
    ax.set_facecolor(SUPERFICIE)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(GRID)
    ax.tick_params(colors=TEXTO_2, labelsize=9, length=0)
    ax.set_title(titulo, loc="left", fontsize=12, fontweight="bold", color=TEXTO, pad=22)
    if subtitulo:
        ax.text(0, 1.02, subtitulo, transform=ax.transAxes, fontsize=9, color=TEXTO_2)


def preparar_datos(df):
    df = df.copy()
    df["mes"] = df["fecha"].dt.month
    df["bruto"] = df["unidades"] * df["precio_unitario"]
    df["descuento_eur"] = df["bruto"] - df["ingreso_neto"]
    df["perdida"] = df["ingreso_neto"] - df["ingreso_efectivo"]
    return df


def panel_kpis(fig, df) -> None:
    bruto = df["bruto"].sum()
    efectivo = df["ingreso_efectivo"].sum()
    kpis = [
        ("Ingreso efectivo", euros(efectivo)),
        ("Pedidos", f"{len(df)}"),
        ("Ticket medio", f"{efectivo / (df['devuelto'] == 'No').sum():,.0f} €".replace(",", ".")),
        ("Tasa de devolución", f"{(df['devuelto'] != 'No').mean():.1%}".replace(".", ",")),
        ("Se queda por el camino", f"{1 - efectivo / bruto:.1%}".replace(".", ",")),
    ]
    for i, (etiqueta, valor) in enumerate(kpis):
        x = 0.04 + i * 0.19
        fig.text(x, 0.885, etiqueta, fontsize=10, color=TEXTO_2)
        fig.text(x, 0.845, valor, fontsize=22, fontweight="bold", color=TEXTO)


def panel_heatmap(ax, df) -> None:
    tabla = df.pivot_table(
        index="region", columns="mes", values="ingreso_efectivo", aggfunc="sum", fill_value=0
    )
    tabla = tabla.loc[tabla.sum(axis=1).sort_values(ascending=False).index]
    img = ax.imshow(tabla.values, cmap=SECUENCIAL, aspect="auto")

    # Separación de 2px entre celdas
    ax.set_xticks([x - 0.5 for x in range(1, tabla.shape[1])], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, tabla.shape[0])], minor=True)
    ax.grid(which="minor", color=SUPERFICIE, linewidth=2)
    ax.tick_params(which="minor", length=0)

    ax.set_xticks(range(tabla.shape[1]), [MESES[m - 1] for m in tabla.columns])
    ax.set_yticks(range(tabla.shape[0]), tabla.index)

    # Etiqueta solo la mejor celda de cada región
    for fila, region in enumerate(tabla.index):
        col = tabla.loc[region].values.argmax()
        valor = tabla.iloc[fila, col]
        color = "white" if valor > tabla.values.max() * 0.45 else TEXTO
        ax.text(col, fila, euros(valor), ha="center", va="center", fontsize=8, color=color)

    estilo_ejes(ax, "¿Dónde y cuándo se vende?", "Ingreso efectivo por región y mes · la cifra marca el mejor mes de cada región")
    for lado in ax.spines.values():
        lado.set_visible(False)
    barra = plt.colorbar(img, ax=ax, fraction=0.03, pad=0.02)
    barra.outline.set_visible(False)
    barra.ax.tick_params(labelsize=8, colors=TEXTO_2, length=0)
    barra.ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))


def panel_tendencia(ax, df) -> None:
    mensual = df.pivot_table(
        index="mes", columns="categoria", values="ingreso_efectivo", aggfunc="sum", fill_value=0
    )
    orden = mensual.sum().sort_values(ascending=False).index
    for color, cat in zip(SERIES, orden):
        ax.plot(mensual.index, mensual[cat], color=color, linewidth=2, marker="o",
                markersize=5, markeredgecolor=SUPERFICIE, markeredgewidth=1.5, label=cat)

    # Etiquetas al final de cada línea, separadas para que no se pisen
    rango = mensual.values.max()
    separacion = rango * 0.07
    finales = sorted(((mensual[cat].iloc[-1], cat) for cat in orden), reverse=True)
    y_previa = None
    for valor, cat in finales:
        y = valor if y_previa is None else min(valor, y_previa - separacion)
        ax.text(mensual.index[-1] + 0.25, y, cat, va="center", fontsize=9, color=TEXTO)
        y_previa = y

    ax.set_xticks(range(1, 13), MESES)
    ax.set_xlim(0.6, 13.4)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=3, bbox_to_anchor=(0, 1.0))
    estilo_ejes(ax, "Tendencia mensual por categoría", "Ingreso efectivo")


def panel_cascada(ax, df) -> None:
    bruto = df["bruto"].sum()
    descuentos = df["descuento_eur"].sum()
    devoluciones = df["perdida"].sum()
    efectivo = df["ingreso_efectivo"].sum()

    pasos = [
        ("Ingreso bruto", 0, bruto, AZUL),
        ("Descuentos", bruto - descuentos, descuentos, GRIS),
        ("Devoluciones", efectivo, devoluciones, ROJO),
        ("Ingreso efectivo", 0, efectivo, AZUL),
    ]
    for i, (nombre, base, alto, color) in enumerate(pasos):
        ax.bar(i, alto, bottom=base, color=color, width=0.6)
        signo = "−" if nombre in ("Descuentos", "Devoluciones") else ""
        ax.text(i, base + alto + bruto * 0.015, signo + euros(alto),
                ha="center", va="bottom", fontsize=10, fontweight="bold", color=TEXTO)
        if signo:
            ax.text(i, base + alto / 2, f"{alto / bruto:.1%}".replace(".", ","),
                    ha="center", va="center", fontsize=9, color="white")

    # Líneas conectoras entre barras
    niveles = [bruto, bruto - descuentos, efectivo]
    for i, nivel in enumerate(niveles):
        ax.plot([i + 0.3, i + 0.7], [nivel, nivel], color=TEXTO_2, linewidth=0.8, linestyle=":")

    ax.set_xticks(range(len(pasos)), [p[0] for p in pasos])
    ax.set_ylim(0, bruto * 1.12)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    estilo_ejes(ax, "De bruto a efectivo", "Cuánto dinero se pierde en descuentos y devoluciones")


def panel_productos(ax, df) -> None:
    prod = df.groupby("producto").agg(
        unidades=("unidades", "sum"),
        ingreso=("ingreso_efectivo", "sum"),
        perdida=("perdida", "sum"),
        neto=("ingreso_neto", "sum"),
    )
    prod["tasa"] = prod["perdida"] / prod["neto"]
    media = df["perdida"].sum() / df["ingreso_neto"].sum()

    tamanos = 80 + 1400 * prod["ingreso"] / prod["ingreso"].max()
    colores = [ROJO if t > media else AZUL for t in prod["tasa"]]
    ax.scatter(prod["tasa"], prod["ingreso"], s=tamanos, c=colores, alpha=0.85,
               edgecolors=SUPERFICIE, linewidths=2, zorder=3)
    # Escala logarítmica: separa los productos pequeños sin aplastarlos contra el eje
    ax.set_yscale("log")
    for (nombre, fila), s in zip(prod.iterrows(), tamanos):
        radio = (s ** 0.5) / 2 + 4
        ax.annotate(nombre, (fila["tasa"], fila["ingreso"]), xytext=(radio, 0),
                    textcoords="offset points", ha="left", va="center", fontsize=9, color=TEXTO)

    ax.axvline(media, color=TEXTO_2, linewidth=1, linestyle="--", zorder=1)
    ax.text(media, 0.02, f" media {media:.1%}".replace(".", ","), transform=ax.get_xaxis_transform(),
            fontsize=8, color=TEXTO_2, va="bottom")
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.yaxis.set_major_locator(mtick.FixedLocator([5e4, 1e5, 2e5, 5e5, 1e6, 2e6]))
    ax.yaxis.set_minor_locator(mtick.NullLocator())
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: euros(v)))
    ax.set_xlabel("% del ingreso perdido por devoluciones", fontsize=9, color=TEXTO_2)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.margins(x=0.12, y=0.15)
    ax.set_xlim(right=ax.get_xlim()[1] + 0.03)  # hueco para la etiqueta del punto más a la derecha
    estilo_ejes(ax, "Mapa de productos", "Tamaño = ingreso efectivo · rojo = devuelve más que la media")


def main() -> None:
    analizador = AnalizadorVentas(RUTA_CSV)
    df = preparar_datos(analizador.leer_datos())

    plt.rcParams["font.family"] = FUENTES
    fig = plt.figure(figsize=(16, 11), facecolor=SUPERFICIE)
    fig.text(0.04, 0.955, "Ventas 2026 · panel general", fontsize=20, fontweight="bold", color=TEXTO)

    panel_kpis(fig, df)
    rejilla = fig.add_gridspec(2, 2, left=0.06, right=0.96, top=0.76, bottom=0.06,
                               hspace=0.45, wspace=0.22)
    panel_heatmap(fig.add_subplot(rejilla[0, 0]), df)
    panel_tendencia(fig.add_subplot(rejilla[0, 1]), df)
    panel_cascada(fig.add_subplot(rejilla[1, 0]), df)
    panel_productos(fig.add_subplot(rejilla[1, 1]), df)

    fig.savefig(RUTA_SALIDA, dpi=130, facecolor=SUPERFICIE)
    print(f"Dashboard guardado en: {RUTA_SALIDA}")
    plt.show()


if __name__ == "__main__":
    main()
