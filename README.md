# Sales Analytics in Python

An object-oriented Python class that loads, cleans and analyses a year of sales orders with **pandas**, and produces six charts with **matplotlib**.

## What it answers

- **How much money is lost to returns?** Net revenue is €3.18M, but returned orders take **€498k** (15.7%), leaving **€2.68M** of effective revenue.
- **Where do we sell?** The **North** region brings in **62.5%** of effective revenue; the East only 2.4%.
- **What do we sell?** **Consulting** is about **71%** of effective revenue, well ahead of Software and Hardware.
- **Which products get returned the most?** *Team Training* has the highest return rate (**24%** of units), and it is not because of discounts: it has one of the lowest average discounts.

## Charts

| | |
|---|---|
| ![Sales over time](images/evolucion_ventas.svg) | ![Revenue by region](images/ingresos_region.svg) |
| ![Return rate by product](images/porcentaje_devoluciones.svg) | ![Monthly revenue by category](images/ingresos_mensuales_categoria.svg) |
| ![Revenue by channel](images/reparto_canal.svg) | ![Discount vs return rate](images/descuento_vs_devolucion.svg) |

The first three charts were built in class; the last three (monthly revenue by category, channel split, and discount vs. return rate by product) were added afterwards in the same style.

## How it works

Everything lives in one class, `AnalizadorVentas` (`src/analizadorventas.py`):

| Step | Method |
|---|---|
| Load the CSV and parse dates | `leer_datos()` |
| Fill missing units, prices and discounts | `_rellenar_valores_faltantes()` |
| Compute net revenue (after discount) and effective revenue (after returns) | `calcular_ingresos()` |
| Return rate and money lost per product | `calcular_porcentaje_devoluciones()` |
| Console summaries, by category, region, channel or product | `mostrar_resumen_general()`, `resumir_por_categoria_valida()` |
| Export the returns summary | `guardar_devoluciones_csv()` |
| Charts | `visualizar_evolucion_ventas()`, `visualizar_ingresos_por_categoria_valida()`, `visualizar_porcentaje_devoluciones()`, `visualizar_ingresos_mensuales_por_categoria()`, `visualizar_reparto_por_canal()`, `visualizar_descuento_vs_devolucion()` |

Grouping columns are checked against an allow-list (`CATEGORIAS_VALIDAS`), and every method that needs loaded data raises a clear error if it is called too early.

## Run it

Requires Python 3.10+.

```bash
pip install -r requirements.txt
python src/analizadorventas.py
```

Charts are saved to `output/charts/` and the returns summary to `output/tables/`.

## Data

`data/ventas.csv` holds 635 orders from 2026 for a fictional B2B tech company. Each order has a date, region, channel, category, product, units, unit price, discount and a returned flag. It is a synthetic practice dataset, with a few missing values on purpose to exercise the cleaning step.

## Skills shown

Python · object-oriented programming · pandas (cleaning, `groupby`/`agg`, `unstack`, dates) · matplotlib (line, bar, grouped bar and pie charts)

---

Built by **Jaime Montero Anaya** as part of the *Programming II* course in the Bachelor in Business Analytics at Universidad Autónoma de Madrid. Code and comments are in Spanish.

[LinkedIn](https://www.linkedin.com/in/jaime-montero-anaya-5b64b12a3)
