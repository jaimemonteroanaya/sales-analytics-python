"""AnalizadorVentas: carga, limpia, resume y visualiza un CSV de pedidos."""
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path

# Rutas relativas a la raíz del repositorio (funcionan desde cualquier carpeta)
RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "ventas.csv"
GRAFICOS = RAIZ / "output" / "charts"
TABLAS = RAIZ / "output" / "tables"
GRAFICOS.mkdir(parents=True, exist_ok=True)
TABLAS.mkdir(parents=True, exist_ok=True)
FUENTES = ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"]


class AnalizadorVentas:
    """Carga, depura, analiza y visualiza datos de ventas."""

    # Variable de clase con las columnas válidas para agrupar en resúmenes y gráficos
    CATEGORIAS_VALIDAS: tuple[str, ...] = ("categoria", "region", "canal", "producto")

    def __init__(self, ruta_csv: str | Path = DATOS):
        """Inicializa el analizador con la ruta del archivo CSV."""
        self.ruta_csv = ruta_csv
        self.df: pd.DataFrame | None = None
        self.df_devoluciones: pd.DataFrame | None = None

    def leer_datos(self, mostrar_info: bool = False) -> pd.DataFrame:
        """Lee el CSV, rellena valores faltantes, calcula ingresos y muestra info si se pide.

        Modifica el atributo DataFrame `self.df`.
        """
        self.df = pd.read_csv(self.ruta_csv, parse_dates=["fecha"])
        self._rellenar_valores_faltantes()
        self.calcular_ingresos()

        if mostrar_info:
            print("Información del DataFrame:")
            print(self.df.info())

        return self.df

    def _rellenar_valores_faltantes(self) -> None:
        """Método privado: rellena los valores vacíos (NaN) con 0 en columnas clave.

        Modifica el atributo DataFrame `self.df`.
        """
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        self.df["descuento"] = self.df["descuento"].fillna(0)
        self.df["unidades"] = self.df["unidades"].fillna(0)
        self.df["precio_unitario"] = self.df["precio_unitario"].fillna(0)

    def calcular_ingresos(self) -> pd.DataFrame:
        """Calcula 'ingreso_neto' e 'ingreso_efectivo' a partir de los datos del pedido.

        Modifica el atributo DataFrame `self.df`.
        """
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        # Ingreso neto aplicando el descuento sobre unidades y precio unitario
        self.df["ingreso_neto"] = (
            self.df["unidades"]
            * self.df["precio_unitario"]
            * (1 - self.df["descuento"])
        )

        # Ingreso efectivo: vale ingreso_neto si no fue devuelto ('No'), o 0 si fue devuelto
        self.df["ingreso_efectivo"] = self.df["ingreso_neto"].where(
            self.df["devuelto"] == "No", 0
        )

        return self.df

    def calcular_porcentaje_devoluciones(self, imprimir: bool = True) -> pd.DataFrame:
        """Calcula el porcentaje devuelto y el dinero perdido por devoluciones por producto.

        Modifica el atributo DataFrame `self.df` y actualiza `self.df_devoluciones`.
        """
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        # Conserva las unidades solo si el pedido no fue devuelto ('No')
        self.df["unidades_efectivas"] = self.df["unidades"].where(
            self.df["devuelto"] == "No", 0
        )

        # Calcula el dinero perdido en cada fila debido a devoluciones
        self.df["perdida_devoluciones"] = (
            self.df["ingreso_neto"] - self.df["ingreso_efectivo"]
        )

        # Agrupa por producto para obtener métrica
        resumen_temporal = self.df.groupby("producto").agg(
            unidades=("unidades", "sum"),
            unidades_efectivas=("unidades_efectivas", "sum"),
            precio=("precio_unitario", "mean"),
            descuento_medio=("descuento", "mean"),
            ingreso_neto=("ingreso_neto", "sum"),
            ingreso_efectivo=("ingreso_efectivo", "sum"),
            perdida_devoluciones=("perdida_devoluciones", "sum"),
        )

        # Calcula el porcentaje devuelto y evita NaN si el total de unidades es 0
        resumen_temporal["percent_return"] = (
            (resumen_temporal["unidades"] - resumen_temporal["unidades_efectivas"])
            / resumen_temporal["unidades"]
        ).fillna(0)

        # Ordena de mayor a menor porcentaje devuelto y elimina la columna auxiliar
        self.df_devoluciones = resumen_temporal.sort_values(
            by="percent_return", ascending=False
        ).drop(columns="unidades_efectivas")

        if imprimir:
            print("\nResumen de devoluciones y métricas por producto:")
            print(self.df_devoluciones)

        return self.df_devoluciones

    def mostrar_resumen_general(self) -> None:
        """Muestra por consola los totales generales de ventas, ingresos y devoluciones."""
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        unidades_totales = self.df["unidades"].sum()
        ingreso_neto_total = self.df["ingreso_neto"].sum()
        ingreso_efectivo_total = self.df["ingreso_efectivo"].sum()
        perdida_total = ingreso_neto_total - ingreso_efectivo_total

        print("\n--- Resumen general de ventas ---")
        print(f"Unidades totales: {unidades_totales:.0f}")
        print(f"Ingreso neto total: {ingreso_neto_total:.2f} €")
        print(f"Ingreso efectivo total: {ingreso_efectivo_total:.2f} €")
        print(f"Dinero perdido por devoluciones: {perdida_total:.2f} €")

    def resumir_por_categoria_valida(self, categoria: str = "categoria") -> pd.DataFrame:
        """Agrupa y muestra unidades, ingresos y pérdidas según la categoría indicada."""
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        self._comprobar_categoria_valida(categoria)

        perdida_fila = self.df["ingreso_neto"] - self.df["ingreso_efectivo"]
        resumen = (
            self.df.assign(perdida_devoluciones=perdida_fila)
            .groupby(categoria)
            .agg(
                unidades=("unidades", "sum"),
                ingreso_neto=("ingreso_neto", "sum"),
                ingreso_efectivo=("ingreso_efectivo", "sum"),
                perdida_devoluciones=("perdida_devoluciones", "sum"),
            )
            .sort_values(by="ingreso_efectivo", ascending=False)
        )

        print(f"\nResumen por '{categoria}':")
        print(resumen)
        return resumen

    def guardar_devoluciones_csv(self, ruta_salida: str | Path = TABLAS / "resumen_devoluciones.csv") -> None:
        """Guarda el resumen de devoluciones en un archivo CSV."""
        if self.df_devoluciones is None:
            raise ValueError("Primero debes ejecutar calcular_porcentaje_devoluciones().")

        self.df_devoluciones.to_csv(ruta_salida)
        print(f"Guardado en CSV: {ruta_salida}")

    def visualizar_evolucion_ventas(self, ruta_guardar: str | Path | None = None) -> None:
        """Visualiza una línea con la evolución de los ingresos efectivos en el tiempo."""
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        ventas_por_fecha = (
            self.df.groupby("fecha")["ingreso_efectivo"].sum().sort_index()
        )

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(ventas_por_fecha.index, ventas_por_fecha, marker="o")
        ax.set_title("Evolución temporal de ventas (ingreso efectivo)")
        ax.set_xlabel("Fecha")
        ax.set_ylabel("Ingreso efectivo (€)")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, linestyle="--", alpha=0.5)
        fig.tight_layout()

        if ruta_guardar:
            fig.savefig(ruta_guardar)
            print(f"Gráfico guardado en: {ruta_guardar}")

        plt.show()

    def visualizar_ingresos_por_categoria_valida(
        self, 
        categoria: str = "categoria", 
        ruta_guardar: str | Path | None = None
        ) -> None:
        """Visualiza barras del ingreso efectivo agrupado por la categoría elegida."""
        if self.df is None:
            raise ValueError("Primero debes ejecutar leer_datos() para cargar el DataFrame.")

        self._comprobar_categoria_valida(categoria)

        ingresos = (
            self.df.groupby(categoria)["ingreso_efectivo"]
            .sum()
            .sort_values(ascending=False)
        )

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(ingresos.index, ingresos)
        ax.set_title(f"Ingresos reales por {categoria}")
        ax.set_xlabel(categoria.capitalize())
        ax.set_ylabel("Ingreso efectivo (€)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        fig.tight_layout()

        if ruta_guardar:
            fig.savefig(ruta_guardar)
            print(f"Gráfico guardado en: {ruta_guardar}")

        plt.show()

    def visualizar_porcentaje_devoluciones(self, ruta_guardar: str | Path | None = None) -> None:
        """Visualiza barras con el porcentaje devuelto de cada producto."""
        if self.df_devoluciones is None:
            raise ValueError("Primero debes ejecutar calcular_porcentaje_devoluciones().")

        porcentajes = self.df_devoluciones["percent_return"] * 100

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(porcentajes.index, porcentajes)
        ax.set_title("Porcentaje devuelto por producto")
        ax.set_xlabel("Producto")
        ax.set_ylabel("Porcentaje devuelto (%)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        fig.tight_layout()

        if ruta_guardar:
            fig.savefig(ruta_guardar)
            print(f"Gráfico guardado en: {ruta_guardar}")

        plt.show()

    def _comprobar_categoria_valida(self, categoria: str) -> None:
        """Comprueba que la columna elegida esté dentro de CATEGORIAS_VALIDAS."""
        if categoria not in self.CATEGORIAS_VALIDAS:
            raise ValueError(
                f"Categoría no válida '{categoria}'. Opciones permitidas: {self.CATEGORIAS_VALIDAS}"
            )


if __name__ == "__main__":

    analizador = AnalizadorVentas(DATOS)

    analizador.leer_datos(mostrar_info=True)
    analizador.mostrar_resumen_general()
    analizador.calcular_porcentaje_devoluciones()
    analizador.resumir_por_categoria_valida("categoria")

    analizador.guardar_devoluciones_csv()

    analizador.visualizar_evolucion_ventas(ruta_guardar=GRAFICOS / "evolucion_ventas.png")
    analizador.visualizar_ingresos_por_categoria_valida(
        categoria="region", ruta_guardar=GRAFICOS / "ingresos_region.png"
    )

    analizador.visualizar_porcentaje_devoluciones(ruta_guardar=GRAFICOS / "porcentaje_devoluciones.png")
    
