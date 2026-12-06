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


chk = load("01_consistency_check/check_master_data.py")
sql = load("02_sql_reporting/run_sql.py")
pipe = load("03_report_pipeline/pipeline.py")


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
