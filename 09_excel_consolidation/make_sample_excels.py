"""Create the messy Excel files this demo consolidates (all fictional).

The mess is the kind I actually ran into, re-created on fake data:
  - two planning files whose sheet names and headers changed between seasons
  - a header row that is not the first row, and duplicated header names
  - a sales export where a combined region code (HMD) sits next to the codes it already includes (HK, TW)
  - sales in two currencies
  - the same item written in Korean, English or as a code

Run:  python 09_excel_consolidation/make_sample_excels.py      -> data/excel/*.xlsx
"""
import random
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "excel"
ITEMS = [("JP", "점퍼"), ("WJ", "Wind Jacket"), ("MT", "맨투맨"), ("HD", "Hoodie")]


def _save(wb, name):
    OUT.mkdir(parents=True, exist_ok=True)
    wb.save(OUT / name)


def make(seed=3):
    rng = random.Random(seed)
    styles = {"27S": [f"7A{code}{i:03d}" for code, _ in ITEMS for i in range(1, 6)],
              "27F": [f"7A{code}{i:03d}" for code, _ in ITEMS for i in range(11, 16)]}

    # planning RAW, spring: sheet "27S_APP", header in row 1, item as code
    wb = Workbook(); ws = wb.active; ws.title = "27S_APP"
    ws.append(["STYLE_CD", "ITEM", "TAG_KR", "TAG_CN", "ORD_QTY_KR", "ORD_QTY_CN"])
    for st in styles["27S"]:
        ws.append([st, st[2:4], rng.choice([79000, 89000, 99000]), rng.choice([599, 699, 799]),
                   rng.randint(3, 12) * 100, rng.randint(2, 10) * 100])
    _save(wb, "planning_27S.xlsx")

    # planning RAW, fall: sheet renamed "27F", a title row above the header, Korean headers, item in words
    wb = Workbook(); ws = wb.active; ws.title = "27F"
    ws.append(["27F 기획 RAW (수정 금지)"])
    ws.append(["품번", "아이템", "KR 택가", "CN 택가", "KR 오더수량", "CN 오더수량", "KR 오더수량"])  # duplicated header
    names = dict(ITEMS)
    for st in styles["27F"]:
        q = rng.randint(3, 12) * 100
        ws.append([st, names[st[2:4]], rng.choice([129000, 149000]), rng.choice([899, 999]), q, rng.randint(2, 10) * 100, q])
    _save(wb, "planning_27F.xlsx")

    # sales export: one row per style x region; HMD = HK + TW combined, exported alongside HK and TW
    wb = Workbook(); ws = wb.active; ws.title = "export"
    ws.append(["Style No", "Season", "Region", "Currency", "Sales Qty", "Sales Amount"])
    for season, sts in styles.items():
        for st in sts:
            kr = rng.randint(50, 600); cn = rng.randint(30, 500); hk = rng.randint(0, 40); tw = rng.randint(0, 40)
            ws.append([st, season, "KR", "KRW", kr, kr * 90000])
            ws.append([st, season, "CN", "CNY", cn, cn * 650])
            ws.append([st, season, "HK", "KRW", hk, hk * 90000])
            ws.append([st, season, "TW", "KRW", tw, tw * 90000])
            ws.append([st, season, "HMD", "KRW", hk + tw, (hk + tw) * 90000])
    _save(wb, "sales_export.xlsx")
    return OUT


if __name__ == "__main__":
    out = make()
    print(f"[OK] {len(list(out.glob('*.xlsx')))} messy Excel files -> {out.relative_to(ROOT)}")
