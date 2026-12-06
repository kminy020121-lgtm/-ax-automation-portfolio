"""Tests for the demos. Run:  python -m pytest tests   (or  python tests/test_demos.py)"""
import importlib.util
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, str(ROOT / "01_registration_automation"))   # register.py imports registry
reg = load("01_registration_automation/register.py")
registry = load("01_registration_automation/registry.py")
chk = load("02_consistency_check/check_master_data.py")
sql = load("03_sql_reporting/run_sql.py")
pipe = load("04_report_pipeline/pipeline.py")


def _row(style, item, color="07BK"):
    return {"style_no": style, "season": "27S", "item": item, "color_code": color, "registered": "N"}


def test_rules_decide_register_skip_review():
    d = reg.decide(_row("7APT0016", "PT"))
    assert d["action"] == "register" and d["attrs"]["descriptive"] == "Fleece pants" and d["asset"] == "TEAM-07"
    assert reg.decide(_row("7APT0012", "PT"))["attrs"]["descriptive"] == "Pants"
    assert reg.decide(_row("7ACP0010", "CP"))["action"] == "skip"
    assert reg.decide(_row("7XJP0010", "JP"))["action"] == "review"          # unknown gender code
    assert reg.decide(_row("7ASK0010", "SK"))["action"] == "review"          # women-only item marked adult
    assert reg.decide(_row("7AJP0010", "JP", "88BK"))["action"] == "review"  # unknown team


def test_registration_run_saves_plan_and_verifies(tmp_path=None):
    import tempfile
    tmp = Path(tmp_path or tempfile.mkdtemp())
    rows = [_row("7AJP0011", "JP"), _row("7FSK0022", "SK", "43WH"), _row("7ACP0033", "CP"), _row("7XMT0044", "MT")]
    r = registry.SqliteRegistry(tmp / "r.sqlite", rows)
    s = reg.run(r, "27S", preview_path=tmp / "preview.csv")
    assert (s["to_register"], s["saved"], s["skipped"], len(s["review"])) == (2, 2, 1, 1)
    assert s["verify_failures"] == []
    assert {x["style_no"] for x in r.search_unregistered("27S")} == {"7ACP0033", "7XMT0044"}
    r.close()


def test_pilot_stops_batch_when_readback_differs(tmp_path=None):
    import tempfile
    tmp = Path(tmp_path or tempfile.mkdtemp())

    class Faulty(registry.SqliteRegistry):        # the system silently stores a different asset code
        def save(self, style_no, attrs, asset):
            super().save(style_no, attrs, "TEAM-99")

    r = Faulty(tmp / "r.sqlite", [_row("7AJP0011", "JP"), _row("7AMT0012", "MT")])
    s = reg.run(r, "27S", preview_path=tmp / "preview.csv")
    assert s["saved"] == 1 and s["verify_failures"]                  # only the pilot was written
    assert [x["style_no"] for x in r.search_unregistered("27S")] == ["7AMT0012"]
    r.close()


def test_fiber_formats_match():
    abbr = chk.RULES["fields"][2]["abbr"]
    assert chk.norm_fiber("Wool 70% / Polyester 30%", abbr) == chk.norm_fiber("P30 W70", abbr)


def test_clean_row_has_no_issue():
    a = [{"product_id": "X1", "category": "점퍼", "fabric": "POLY TWILL", "fiber_content": "Nylon 100%", "fill_type": ""}]
    b = [{"product_id": "X1", "CATEGORY": "Jumper", "FABRIC_NM": "POLY TWILL_123", "FIBER_CONTENT": "N100", "FILL_TYPE": ""}]
    issues, _ = chk.check(a, b)
    assert issues == []


def test_detects_wrong_value_and_missing_row():
    a = [{"product_id": "X1", "category": "점퍼", "fabric": "POLY TWILL", "fiber_content": "Nylon 100%", "fill_type": ""},
         {"product_id": "X2", "category": "자켓", "fabric": "POLY TWILL", "fiber_content": "Nylon 100%", "fill_type": ""}]
    b = [{"product_id": "X1", "CATEGORY": "Jacket", "FABRIC_NM": "POLY TWILL_1", "FIBER_CONTENT": "N100", "FILL_TYPE": ""}]
    issues, stats = chk.check(a, b)
    assert {(i["product_id"], i["field"]) for i in issues} == {("X1", "Category"), ("X2", "(row)")}
    assert stats["products_with_issues"] == 2


def test_sql_total_equals_raw_sum():
    con = duckdb.connect()
    df = sql.run(con)
    assert sql.verify(con, df) == df["sale_amt"].sum()


def test_pipeline_rule_summary():
    stats = pipe.aggregate(pipe.collect(8))
    assert stats["total"] > 0 and "comments this week" in pipe.rule_summary(stats)


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"[OK] {t.__name__}")
    print(f"[OK] {len(tests)} tests passed")
    sys.exit(0)
