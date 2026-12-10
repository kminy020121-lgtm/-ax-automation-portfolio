"""Scattered Excel files -> one cleaned dataset -> one dashboard, with a verification step.

Real work: our season planning RAW, sales, order and labeling data lived in separate Excel files and
sheets, so the same metric showed different numbers depending on the file. I consolidated them into
team dashboards that rebuild when a new RAW file is uploaded. This re-creates the pattern on fake data.

Cleaning rules (cleaning.json):
  - find columns by header name (aliases), never by position; find the header row instead of assuming row 1
  - duplicated header names: keep the first
  - combined region codes: keep the combined code, drop the parts it includes (no double counting)
  - one currency: convert with a fixed season rate
  - one vocabulary: map item words / codes to one value
Single source per metric: orders come only from planning RAW, sales only from the sales export.

Run:  python 09_excel_consolidation/consolidate.py
Out:  reports/consolidated.csv, reports/dashboard.html
"""
import csv
import html
import json
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RULES = json.loads((HERE / "cleaning.json").read_text(encoding="utf-8"))


def read_sheet(path, needed):
    """Return rows as dicts keyed by standard names. Header row = first row containing all needed fields."""
    wb = load_workbook(path, data_only=True, read_only=False)
    ws = wb.worksheets[0]                      # sheet names change every season: do not rely on them
    alias = {a.strip().lower(): std for std, names in RULES["headers"].items() for a in names}
    rows = list(ws.iter_rows(values_only=True))
    for h, row in enumerate(rows):
        cols = {}
        for i, v in enumerate(row):
            std = alias.get(str(v).strip().lower()) if v is not None else None
            if std and std not in cols:        # duplicated header: keep the first
                cols[std] = i
        if set(needed) <= set(cols):
            return [{k: r[i] for k, i in cols.items()} for r in rows[h + 1:] if r[cols[needed[0]]]], path.name
    raise ValueError(f"{path.name}: header row with {needed} not found")


def season_of(path_name):
    return next(s for s in RULES["fx_cny_krw"] if s in path_name)


def load_orders(paths):
    out = {}
    for p in paths:
        rows, _ = read_sheet(p, ["style", "item", "tag_kr", "tag_cn", "ord_kr", "ord_cn"])
        season = season_of(p.name)
        fx = RULES["fx_cny_krw"][season]
        for r in rows:
            out[r["style"]] = {"style": r["style"], "season": season,
                               "item": RULES["items"].get(str(r["item"]).strip().lower(), "?"),
                               "order_qty": r["ord_kr"] + r["ord_cn"],
                               "order_amt": r["ord_kr"] * r["tag_kr"] + r["ord_cn"] * r["tag_cn"] * fx}
    return out


def load_sales(path):
    rows, _ = read_sheet(path, ["style", "season", "region", "currency", "sale_qty", "sale_amt"])
    drop = {part for parts in RULES["combined_regions"].values() for part in parts}
    sales = defaultdict(lambda: {"sale_qty": 0, "sale_amt": 0})
    dropped = 0
    for r in rows:
        if r["region"] in drop:                # already inside the combined code
            dropped += 1
            continue
        fx = RULES["fx_cny_krw"][r["season"]] if r["currency"] == "CNY" else 1
        sales[r["style"]]["sale_qty"] += r["sale_qty"]
        sales[r["style"]]["sale_amt"] += r["sale_amt"] * fx
    return dict(sales), rows, dropped


def consolidate(xl_dir):
    orders = load_orders(sorted(xl_dir.glob("planning_*.xlsx")))
    sales, raw_sales, dropped = load_sales(xl_dir / "sales_export.xlsx")
    data = []
    for st, o in sorted(orders.items()):
        s = sales.get(st, {"sale_qty": 0, "sale_amt": 0})
        data.append({**o, **s, "sell_through": round(s["sale_qty"] / o["order_qty"], 3) if o["order_qty"] else 0})
    return data, raw_sales, dropped


def verify(data, raw_sales):
    """Total = sum of parts, and the dashboard total equals the raw export minus the combined-code parts."""
    drop = {part for parts in RULES["combined_regions"].values() for part in parts}
    raw_qty = sum(r["sale_qty"] for r in raw_sales if r["region"] not in drop)
    by_item = defaultdict(int)
    for d in data:
        by_item[d["item"]] += d["sale_qty"]
    total = sum(d["sale_qty"] for d in data)
    assert total == sum(by_item.values()) == raw_qty, (total, sum(by_item.values()), raw_qty)
    assert all(d["item"] != "?" for d in data), "unmapped item names"
    return total


def render(data):
    agg = defaultdict(lambda: defaultdict(float))
    for d in data:
        for k in ("order_qty", "order_amt", "sale_qty", "sale_amt"):
            agg[(d["season"], d["item"])][k] += d[k]
    rows = "".join(f"<tr><td>{s}</td><td>{html.escape(i)}</td><td>{v['order_qty']:,.0f}</td><td>{v['order_amt'] / 1e6:,.1f}</td>"
                   f"<td>{v['sale_qty']:,.0f}</td><td>{v['sale_amt'] / 1e6:,.1f}</td><td>{v['sale_qty'] / v['order_qty']:.0%}</td></tr>"
                   for (s, i), v in sorted(agg.items()))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Season dashboard (demo)</title>
<style>:root{{--ink:#1f2937;--hairline:#e5e7eb;--surface-soft:#f9fafb}}
body{{font-family:Inter,Arial,sans-serif;max-width:860px;margin:40px auto;color:var(--ink)}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid var(--hairline);padding:6px 8px;text-align:right}}
td:nth-child(-n+2),th:nth-child(-n+2){{text-align:left}}th{{background:var(--surface-soft);font-weight:600}}</style></head><body>
<h1>Season dashboard — one source per metric</h1>
<p>Orders: planning RAW · Sales: sales export (combined region codes not double counted) · Amounts in KRW million</p>
<table><tr><th>Season</th><th>Item</th><th>Order qty</th><th>Order amt</th><th>Sales qty</th><th>Sales amt</th><th>Sell-through</th></tr>{rows}</table>
</body></html>"""


def main():
    xl = ROOT / "data" / "excel"
    if not xl.exists():
        import make_sample_excels
        make_sample_excels.make()
    data, raw_sales, dropped = consolidate(xl)
    total = verify(data, raw_sales)
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    with open(out / "consolidated.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    (out / "dashboard.html").write_text(render(data), encoding="utf-8")
    print(f"[OK] 3 Excel files -> {len(data)} styles in one dataset -> reports/consolidated.csv, reports/dashboard.html")
    print(f"[OK] dropped {dropped} region rows already inside a combined code (would have double counted)")
    print(f"[OK] verified: total sales qty {total:,} = sum by item = raw export without duplicates")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE))
    main()
