# 09 — Scattered Excel files → one cleaned dataset → one dashboard

**Real work:** season planning RAW, sales, order and labeling data lived in separate Excel files and
sheets, so the same metric showed different numbers depending on which file you opened. I consolidated
them into team dashboards: upload a new RAW file, press update, and the server rebuilds the dashboard
(about 5 minutes); a separate check makes totals match before anything is shared. This folder
re-creates the pattern on fictional files.

```
planning_27S.xlsx ┐  find header row · columns by name · first of duplicated headers
planning_27F.xlsx ┼─ item words/codes -> one value · CNY -> KRW at the season rate
sales_export.xlsx ┘  combined region code kept, its parts dropped (no double counting)
        │
        ▼  one source per metric: orders = planning RAW, sales = sales export
reports/consolidated.csv  ->  reports/dashboard.html   (+ verify: total = sum of parts = raw without duplicates)
```

| File | Role |
|---|---|
| `make_sample_excels.py` | Creates three messy Excel files (renamed sheet, title row above the header, duplicated header, Korean/English headers, mixed item names, a combined region code exported next to its parts, two currencies) |
| `cleaning.json` | Cleaning rules as data: header aliases, item vocabulary, combined region codes, season FX rates |
| `consolidate.py` | Reads all files with those rules, builds one dataset, verifies totals, writes the dashboard |

```bash
python 09_excel_consolidation/make_sample_excels.py
python 09_excel_consolidation/consolidate.py
```

Sample output: `3 Excel files -> 40 styles in one dataset`, `dropped 80 region rows already inside a
combined code`, `verified: total sales qty = sum by item = raw export without duplicates`.
