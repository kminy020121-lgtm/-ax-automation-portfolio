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
sys.path.insert(0, str(ROOT / "06_crawl_vision_labeling"))
crawl = load("06_crawl_vision_labeling/crawl_and_label.py")
learn = load("06_crawl_vision_labeling/learn_from_edits.py")
rulef = load("07_ai_rule_files/install.py")
lint = load("07_ai_rule_files/check_html.py")
mkxl = load("09_excel_consolidation/make_sample_excels.py")
cons = load("09_excel_consolidation/consolidate.py")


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



def test_classify_rule_and_fallback():
    assert pipe.classify_rule("Zipper feels cheap") == ("quality", "negative")
    assert pipe.classify_rule("Very warm for the weight") == ("warmth", "positive")
    rows, source, agreement = pipe.classify(pipe.collect(8))
    assert source in ("Claude", "rule-based") and 0 <= agreement <= 1


def test_new_in_is_only_what_was_added():
    w1 = [{"brand": "b", "id": "1"}, {"brand": "b", "id": "2"}]
    w2 = w1 + [{"brand": "b", "id": "3"}]
    assert [p["id"] for p in crawl.new_in(w2, w1)] == ["3"]
    assert crawl.new_in(w1, w1) == []


def test_title_rules_and_manual_edit_wins():
    lab = crawl.label_by_rules("Cropped Faux Leather Hooded Jacket")
    assert lab == {"item": "Jacket", "neck": "Hood", "length": "Cropped", "material": "Leather"}
    assert crawl.label_by_rules("Signature Outer 3")["neck"] == ""        # vague title -> left empty, not guessed
    rows = crawl.apply_edits([{"brand": "b", "id": "1", "neck": ""}], [{"brand": "b", "id": "1", "set": {"neck": "Stand"}}])
    assert rows[0]["neck"] == "Stand" and rows[0]["source_neck"] == "manual"


def test_learn_from_edits_flags_conflicts():
    prods = [{"brand": "b", "id": i, "title": f"Weekend Shell {i}"} for i in "123"]
    edits = [{"brand": "b", "id": "1", "set": {"item": "Jacket", "neck": "Hood"}},
             {"brand": "b", "id": "2", "set": {"item": "Jacket", "neck": "Stand"}},
             {"brand": "b", "id": "3", "set": {"item": "Jacket", "neck": "Hood"}}]
    props = {(p["field"], p["keyword"], p["value"]): p for p in learn.propose(edits, prods, crawl.LABELS)}
    assert props[("item", "shell", "Jacket")]["support"] == 3 and not props[("item", "shell", "Jacket")]["conflict"]
    assert props[("neck", "shell", "Hood")]["conflict"]


def test_rule_install_is_idempotent_and_checker_catches_breaks():
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    rulef.install(tmp)
    rulef.install(tmp)
    assert (tmp / ".claude" / "rules" / "report-design.md").exists()
    assert (tmp / "CLAUDE.md").read_text(encoding="utf-8").count(rulef.MARK) == 1
    ok = "<style>:root{--a:#fff}.x{color:var(--a);font-weight:600;border-radius:12px}</style>"
    bad = "<style>.x{color:#123456;font-weight:700;border-radius:24px}</style>"
    assert lint.check(ok) == [] and len(lint.check(bad)) == 3



def test_excel_consolidation_cleans_and_verifies():
    import tempfile
    mkxl.OUT = Path(tempfile.mkdtemp())
    xl = mkxl.make()
    data, raw, dropped = cons.consolidate(xl)
    assert len(data) == 40 and {d["season"] for d in data} == {"27S", "27F"}
    assert {d["item"] for d in data} == {"Jumper", "Wind Jacket", "Sweatshirt", "Hoodie"}   # one vocabulary
    assert dropped == 80                                                                     # HK/TW inside HMD
    assert cons.verify(data, raw) == sum(d["sale_qty"] for d in data)
    # the duplicated "KR 오더수량" header and the title row in the fall file did not break the read
    assert all(d["order_qty"] > 0 for d in data if d["season"] == "27F")


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"[OK] {t.__name__}")
    print(f"[OK] {len(tests)} tests passed")
    sys.exit(0)
