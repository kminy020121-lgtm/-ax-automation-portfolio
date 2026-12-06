"""Cross-system product data check (registration system vs internal standard sheet).

Re-implements, on synthetic data, the pattern of a consistency-check tool I built and run at work:
two systems describe the same product in different formats (Korean vs English category names,
"Wool 70% / Polyester 30%" vs "P30 W70", fabric codes with suffixes). A manual reviewer compares
them row by row; this script normalizes each field with a rule from rules.json and lists only the
rows a person needs to fix.

Run:  python 02_consistency_check/check_master_data.py
Out:  reports/mismatches.csv  + summary in the console
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = json.loads((Path(__file__).parent / "rules.json").read_text(encoding="utf-8"))


def load(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ── normalizers: each turns a raw value into a comparable form ──
def norm_fiber(value, abbr):
    """'Wool 70% / Polyester 30%' and 'P30 W70' both become {'Polyester': 30, 'Wool': 70}."""
    out = {}
    for name, pct in re.findall(r"([A-Za-z]+)\s*(\d+)%?", value or ""):
        out[abbr.get(name.upper(), name.capitalize())] = int(pct)
    return out


def normalize(rule, value, side):
    value = (value or "").strip()
    m = rule["method"]
    if m == "lookup" and side == "a":
        return rule["lookup"].get(value, value)
    if m == "prefix" and side == "b":
        return value.split(rule["sep"])[0]
    if m == "fiber":
        return norm_fiber(value, rule["abbr"])
    return value


def check(a_rows, b_rows, rules=RULES):
    """Return (issues, stats). An issue = one field on one product that needs a fix."""
    ka, kb = rules["key"]
    b_index = {r[kb]: r for r in b_rows}
    issues = []
    for a in a_rows:
        b = b_index.get(a[ka])
        if b is None:
            issues.append({"product_id": a[ka], "field": "(row)", "system_a": "exists", "system_b": "missing",
                           "action": "Register product in System B"})
            continue
        for rule in rules["fields"]:
            va, vb = normalize(rule, a.get(rule["a"]), "a"), normalize(rule, b.get(rule["b"]), "b")
            if va != vb:
                issues.append({"product_id": a[ka], "field": rule["name"], "system_a": a.get(rule["a"], ""),
                               "system_b": b.get(rule["b"], ""), "action": "Check source and correct"})
    stats = {"products": len(a_rows), "issues": len(issues),
             "products_with_issues": len({i["product_id"] for i in issues}),
             "by_field": Counter(i["field"] for i in issues)}
    return issues, stats


def main():
    a_rows = load(ROOT / "data" / "system_a_products.csv")
    b_rows = load(ROOT / "data" / "system_b_products.csv")
    issues, stats = check(a_rows, b_rows)
    out = ROOT / "reports" / "mismatches.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["product_id", "field", "system_a", "system_b", "action"])
        w.writeheader()
        w.writerows(issues)
    print(f"[OK] checked {stats['products']} products -> {stats['products_with_issues']} need review "
          f"({stats['issues']} field issues)")
    for field, n in stats["by_field"].most_common():
        print(f"     {field:<14} {n}")
    print(f"[OK] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
