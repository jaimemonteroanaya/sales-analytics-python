# Sales Analytics in Python

An object-oriented Python tool that loads, cleans and analyses a year of sales orders, and turns them into two report-style dashboards built with **pandas** and **matplotlib**.

![Sales dashboard](images/dashboard_ventas.svg)

## What it answers

- **How much money do we actually keep?** Gross revenue is €3.40M, but only **€2.68M** survives: discounts take **6.5%** and returns another **14.6%**, so about **21% of gross revenue is lost**.
- **Where and when do we sell?** The **North** region generates **62.5%** of effective revenue, and **Consulting** accounts for roughly **71%** of the total.
- **Which products leak the most?** *Team Training* has the highest return rate (**24%** of units). *Data Audit* is the biggest product but also the biggest absolute loss (**€255k** lost to returns).
- **Which regions underperform?** The **East** region has the highest order return rate (**22.9%**, against an average of **18%**) and only **2.4%** of revenue.

![Sales by region](images/regiones_ventas.svg)

## How it works

```
data/ventas.csv ──► AnalizadorVentas ──► summaries (console + CSV)
                       │
                       ├──► dashboard_ventas.py  → general dashboard (KPIs, heatmap, trend, waterfall, product map)
                       └──► regiones_ventas.py   → regional comparison (small multiples, mix, channels, returns vs discounts)
```

**`src/analizadorventas.py`**: the `AnalizadorVentas` class handles the whole pipeline:

| Step | Method |
|---|---|
| Load the CSV and parse dates | `leer_datos()` |
| Fill missing units, prices and discounts | `_rellenar_valores_faltantes()` |
| Compute net revenue (after discount) and effective revenue (after returns) | `calcular_ingresos()` |
| Return rate and money lost per product | `calcular_porcentaje_devoluciones()` |
| Summaries by category, region, channel or product (validated against an allow-list) | `resumir_por_categoria_valida()` |
| Export results and basic charts | `guardar_devoluciones_csv()`, `visualizar_*()` |

**`src/dashboard_ventas.py`**: a single-image dashboard with 5 KPIs, a region × month heatmap, the monthly trend by category, a gross-to-effective revenue waterfall, and a product bubble map (revenue vs. share lost to returns).

**`src/regiones_ventas.py`**: a regional comparison with one panel per region (the other regions in grey for context), the revenue mix by category, the channel split, and return rate vs. average discount for each region.

## Run it

Requires Python 3.10+.

```bash
pip install -r requirements.txt

python src/analizadorventas.py   # cleaning, summaries and basic charts
python src/dashboard_ventas.py   # general dashboard
python src/regiones_ventas.py    # regional comparison
```

Charts are saved to `output/charts/` and summary tables to `output/tables/`.

## Data

`data/ventas.csv` holds 635 orders from 2026 for a fictional B2B tech company. Each order has a date, region, channel, category, product, units, unit price, discount and a returned flag. It is a synthetic dataset used for practice, and it includes a few missing values on purpose to exercise the cleaning step.

## Skills shown

Python · pandas (cleaning, `groupby`/`agg`, time series) · object-oriented design · matplotlib (custom multi-panel dashboards) · business KPIs (net vs. effective revenue, return rate, average ticket)

---

Built by **Jaime Montero Anaya** as part of the *Programming II* course in the Bachelor in Business Analytics at Universidad Autónoma de Madrid. Code and comments are in Spanish.

[LinkedIn](https://www.linkedin.com/in/jaime-montero-anaya-5b64b12a3)
