"""Generate the synthetic sample data used by every demo in this repository.

All data is fake. Product IDs, names and numbers are random (fixed seed), so the
demos are reproducible and contain no company information.

Run:  python generate_sample_data.py
"""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
random.seed(42)

CATEGORIES = {"점퍼": "Jumper", "자켓": "Jacket", "베스트": "Vest", "코트": "Coat"}
FABRICS = ["NYLON TASLAN", "POLY TWILL", "COTTON CANVAS", "WOOL MELTON", "POLY FLEECE"]
FIBERS = [{"Nylon": 100}, {"Polyester": 100}, {"Cotton": 100}, {"Wool": 70, "Polyester": 30},
          {"Polyester": 88, "Spandex": 12}, {"Cotton": 60, "Nylon": 40}]
ABBR = {"Nylon": "N", "Polyester": "P", "Cotton": "C", "Wool": "W", "Spandex": "SP"}
FILLS = ["", "Duck Down", "Goose Down", "Synthetic"]


def fiber_long(f):   # "Wool 70% / Polyester 30%"  (registration system style)
    return " / ".join(f"{k} {v}%" for k, v in f.items())


def fiber_short(f):  # "P30 W70"  (internal sheet style: abbreviations, different order)
    return " ".join(f"{ABBR[k]}{v}" for k, v in sorted(f.items(), key=lambda kv: kv[0]))


def products(n=120):
    """System A = product registration system, System B = internal standard sheet.
    About 15% of rows get an intentional mismatch so the checker has something to find."""
    a_rows, b_rows = [], []
    for i in range(1, n + 1):
        pid = f"P{i:04d}"
        cat_kr = random.choice(list(CATEGORIES))
        fabric = random.choice(FABRICS)
        fiber = random.choice(FIBERS)
        fill = random.choice(FILLS) if cat_kr in ("점퍼", "베스트") else ""
        a = {"product_id": pid, "category": cat_kr, "fabric": fabric,
             "fiber_content": fiber_long(fiber), "fill_type": fill}
        b = {"product_id": pid, "CATEGORY": CATEGORIES[cat_kr], "FABRIC_NM": f"{fabric}_{random.randint(100, 999)}",
             "FIBER_CONTENT": fiber_short(fiber), "FILL_TYPE": fill}
        r = random.random()
        if r < 0.05:
            b["FIBER_CONTENT"] = fiber_short(random.choice(FIBERS))          # wrong fiber content
        elif r < 0.09:
            b["CATEGORY"] = random.choice([c for c in CATEGORIES.values() if c != b["CATEGORY"]])
        elif r < 0.12:
            a["fill_type"] = "" if fill else ("Duck Down" if cat_kr == "점퍼" else "")  # missing / extra fill
        elif r < 0.15:
            a["fabric"] = random.choice([f for f in FABRICS if f != fabric])
        a_rows.append(a)
        if i % 40 != 0:          # a few products exist only in System A
            b_rows.append(b)
    return a_rows, b_rows


def weekly_sales(styles=30, weeks=8):
    rows = []
    for s in range(1, styles + 1):
        sid, order_qty = f"S{s:03d}", random.randint(800, 3000)
        base = random.uniform(0.02, 0.07) * order_qty
        for w in range(1, weeks + 1):
            qty = max(0, int(base * random.uniform(0.6, 1.5)))
            rows.append({"style_id": sid, "category": random.Random(s).choice(list(CATEGORIES.values())),
                         "week": w, "sale_qty": qty, "sale_amt": qty * random.Random(s).choice([89000, 129000, 159000, 199000]),
                         "order_qty": order_qty})
    return rows


def voc(n=200):
    topics = {"fit": ["Runs small, size up", "Shoulders feel tight", "Length is perfect"],
              "quality": ["Zipper feels cheap", "Stitching came loose", "Fabric feels premium"],
              "warmth": ["Very warm for the weight", "Not warm enough below zero"],
              "color": ["Color looks different from photos", "Love the color"]}
    rows = []
    for i in range(n):
        t = random.choice(list(topics))
        text = random.choice(topics[t])
        sentiment = "negative" if any(w in text.lower() for w in ("small", "tight", "cheap", "loose", "not", "different")) else "positive"
        rows.append({"week": random.choice([7, 8]), "style_id": f"S{random.randint(1, 30):03d}",
                     "topic": t, "sentiment": sentiment, "comment": text})
    return rows


def new_styles(n=80):
    """New styles waiting for license registration (01_registration_automation).
    Mostly apparel in scope, plus non-apparel (out of scope), a few already registered,
    another season, and some rows the rules cannot decide (unknown gender / team / item conflict)."""
    rng = random.Random(7)
    apparel = ["HD", "MT", "JP", "WJ", "TS", "PQ", "PT", "SP", "SK", "OP", "KC"]
    other = ["CP", "BG", "SH", "SO"]
    teams = ["07", "09", "10", "13", "43", "46", "50"]
    rows = []
    for i in range(1, n + 1):
        item = rng.choice(other) if rng.random() < 0.12 else rng.choice(apparel)
        gender = "F" if item in ("SK", "OP") else rng.choice("AAAFM")
        team = rng.choice(teams)
        season = "27S" if rng.random() < 0.9 else "27F"
        r = rng.random()
        if r < 0.04:
            gender = "X"                       # unknown gender code
        elif r < 0.08:
            team = "88"                        # team code not in the logo table
        elif r < 0.10 and item in ("SK", "OP"):
            gender = "A"                       # women-only item marked adult
        rows.append({"style_no": f"7{gender}{item}{i:03d}{rng.choice('0126')}",
                     "season": season, "item": item, "color_code": f"{team}{rng.choice(['BK', 'WH', 'NV', 'CR'])}",
                     "registered": "Y" if rng.random() < 0.1 else "N"})
    return rows


def shop_snapshots():
    """Two weekly snapshots of three fictional brand shops, in the JSON shape many shop platforms expose
    (products -> title, product_type, tags, images). Week 2 adds new products (06_crawl_vision_labeling)."""
    rng = random.Random(11)
    words = {"item": ["Jacket", "Jumper", "Vest", "Coat"],
             "neck": ["Hooded", "Collared", "Stand-collar", "Crew-neck"],
             "length": ["Cropped", "", "Longline"],
             "material": ["Nylon", "Fleece", "Denim", "Faux Leather", "Wool", "Corduroy"]}
    snaps = {}
    for brand in ["northfield", "studio-mono", "harbor-lane"]:
        prods = []
        for i in range(1, 31):
            t = " ".join(x for x in [rng.choice(words["length"]), rng.choice(words["material"]),
                                     rng.choice(words["neck"]), rng.choice(words["item"])] if x)
            if rng.random() < 0.15:            # vague titles: the rules cannot read the neck or material
                t = rng.choice(["Everyday Layer", "The Weekend Shell", "Signature Outer"]) + f" {i}"
            prods.append({"id": f"{brand[:2]}{i:03d}", "title": t, "product_type": "Outerwear",
                          "tags": [], "images": [{"src": f"https://example.com/{brand}/{i}.jpg"}],
                          "variants": [{"price": f"{rng.randint(9, 40) * 10}.00"}], "week": 1 if i <= 24 else 2})
        snaps[brand] = prods
    return snaps


def write(name, rows):
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] data/{name} ({len(rows)} rows)")


if __name__ == "__main__":
    a, b = products()
    write("system_a_products.csv", a)
    write("system_b_products.csv", b)
    write("weekly_sales.csv", weekly_sales())
    write("voc.csv", voc())
    write("new_styles.csv", new_styles())
    import json
    shop = DATA / "shop"
    shop.mkdir(exist_ok=True)
    for brand, prods in shop_snapshots().items():
        for week in (1, 2):
            keep = [{k: v for k, v in p.items() if k != "week"} for p in prods if p["week"] <= week]
            (shop / f"{brand}_w{week}.json").write_text(json.dumps({"products": keep}, indent=1), encoding="utf-8")
    print(f"[OK] data/shop/ (3 brands x 2 weekly snapshots)")
