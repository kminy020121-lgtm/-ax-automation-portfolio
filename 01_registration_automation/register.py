"""Guideline-driven registration automation (synthetic re-creation).

Real work: new apparel styles must be registered in an internal system with the attribute and asset
codes a licensor's guideline requires. I turned that guideline into rules and automated the entry.
Every run follows the same safe order:

  1 preview  decide every unregistered style with rules.json -> register / skip (out of scope) / review
  2 pilot    register ONE style, read it back, stop if anything differs
  3 batch    register the rest
  4 verify   re-query every style from the system and compare with what was planned

Styles the rules cannot decide are never saved: they go to a review list for a person.

Run:  python 01_registration_automation/register.py                    # all steps, local SQLite system
      python 01_registration_automation/register.py --mode preview     # decide only, save nothing
      python 01_registration_automation/register.py --backend browser  # drive the mock screen (Playwright)
"""
import argparse
import csv
import json
from pathlib import Path

from registry import BrowserRegistry, SqliteRegistry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RULES = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
REPORTS = ROOT / "reports"


def decide(row, rules=RULES):
    """One style -> {'action': register | skip | review, 'reason', 'attrs', 'asset'}."""
    style, item = row["style_no"], row["item"]
    out = {"style_no": style, "item": item, "action": "review", "reason": "", "attrs": None, "asset": None}
    if item in rules["out_of_scope_items"]:
        return {**out, "action": "skip", "reason": "out of scope (not apparel)"}
    if item not in rules["scope_items"]:
        return {**out, "reason": f"unknown item {item}"}

    gender = rules["gender_by_char2"].get(style[1])
    if gender is None:
        return {**out, "reason": f"unknown gender code '{style[1]}'"}
    if item in rules["women_only_items"] and gender != "Women":
        return {**out, "reason": f"{item} is women-only but style says {gender}"}

    wp = rules["winter_pants"]
    descriptive = wp["descriptive"] if item in wp["items"] and style.endswith(wp["style_suffix"]) \
        else rules["descriptive_by_item"][item]
    code = rules["attribute_code"].get(f"{descriptive}|{gender}")
    if code is None:
        return {**out, "reason": f"no attribute code for {descriptive} / {gender}"}

    asset = rules["asset_by_color_prefix"].get(row["color_code"][:2])
    if asset is None:
        return {**out, "reason": f"no team logo for color prefix {row['color_code'][:2]}"}

    attrs = {**rules["fixed_attributes"], "gender": gender, "descriptive": descriptive, "attribute_code": code}
    return {**out, "action": "register", "reason": "rules matched", "attrs": attrs, "asset": asset}


def write_preview(decisions, path):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["style_no", "item", "action", "reason", "descriptive", "gender", "attribute_code", "asset_code"])
        for d in decisions:
            a = d["attrs"] or {}
            w.writerow([d["style_no"], d["item"], d["action"], d["reason"],
                        a.get("descriptive", ""), a.get("gender", ""), a.get("attribute_code", ""), d["asset"] or ""])


def check_saved(registry, d):
    """Re-query one style and compare with the plan. Returns a list of differences."""
    got = registry.get(d["style_no"])
    if got is None:
        return ["not found"]
    diffs = [] if got["registered"] == "Y" else ["not registered"]
    diffs += [f"{k}: {got['attrs'].get(k)!r} != {v!r}" for k, v in d["attrs"].items() if got["attrs"].get(k) != v]
    if got["asset_code"] != d["asset"]:
        diffs.append(f"asset: {got['asset_code']!r} != {d['asset']!r}")
    return diffs


def run(registry, season, mode="batch", preview_path=REPORTS / "registration_preview.csv"):
    # 1 preview
    todo = registry.search_unregistered(season)
    decisions = [decide(r) for r in todo]
    write_preview(decisions, preview_path)
    plan = [d for d in decisions if d["action"] == "register"]
    summary = {"season": season, "unregistered": len(todo), "to_register": len(plan),
               "skipped": sum(d["action"] == "skip" for d in decisions),
               "review": [(d["style_no"], d["reason"]) for d in decisions if d["action"] == "review"],
               "saved": 0, "verify_failures": []}
    print(f"[1 preview] {season}: {len(todo)} unregistered -> register {len(plan)}, "
          f"skip {summary['skipped']}, review {len(summary['review'])}  ({preview_path.name})")
    if mode == "preview" or not plan:
        return summary

    # 2 pilot: one record, read back, stop on any difference
    first = plan[0]
    registry.save(first["style_no"], first["attrs"], first["asset"])
    summary["saved"] = 1
    diffs = check_saved(registry, first)
    if diffs:
        summary["verify_failures"].append((first["style_no"], diffs))
        print(f"[2 pilot] {first['style_no']} FAILED: {diffs} -> stopped before batch")
        return summary
    print(f"[2 pilot] {first['style_no']} saved and read back OK")
    if mode == "pilot":
        return summary

    # 3 batch
    for d in plan[1:]:
        registry.save(d["style_no"], d["attrs"], d["asset"])
        summary["saved"] += 1
    print(f"[3 batch] saved {summary['saved']} styles")

    # 4 verify: re-query everything that was planned
    for d in plan:
        diffs = check_saved(registry, d)
        if diffs:
            summary["verify_failures"].append((d["style_no"], diffs))
    left = len(registry.search_unregistered(season))
    expected_left = len(todo) - len(plan)
    ok = not summary["verify_failures"] and left == expected_left
    print(f"[4 verify] {'OK' if ok else 'FAILED'}: {len(plan) - len(summary['verify_failures'])}/{len(plan)} match the plan, "
          f"{left} still unregistered (expected {expected_left}: skipped + review)")
    for s, reason in summary["review"]:
        print(f"           review -> {s}: {reason}")
    return summary


def load_styles():
    with open(ROOT / "data" / "new_styles.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", default="27S")
    ap.add_argument("--mode", choices=["preview", "pilot", "batch"], default="batch")
    ap.add_argument("--backend", choices=["sqlite", "browser"], default="sqlite")
    ap.add_argument("--show", action="store_true", help="browser backend: show the window")
    args = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)
    rows = load_styles()
    reg = BrowserRegistry(rows, headless=not args.show) if args.backend == "browser" \
        else SqliteRegistry(REPORTS / "registry.sqlite", rows)
    try:
        run(reg, args.season, args.mode)
    finally:
        reg.close()
