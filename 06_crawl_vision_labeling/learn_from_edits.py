"""Learn from manual edits: turn repeated corrections into rule proposals.

At work, when a teammate corrects a label, I do not just keep the correction - I look at why it
was wrong and generalize it into a rule so the same mistake does not come back next week.
This script does the first half automatically: it finds title words shared by two or more edits
that set the same value, and proposes them as keyword rules. A person reviews the proposals
before anything is added to labels.json.

Run:  python 06_crawl_vision_labeling/learn_from_edits.py
Out:  reports/rule_proposals.json
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import crawl_and_label as cl  # noqa: E402

STOP = {"the", "a", "an", "and", "with", "layer", "outer"}


def propose(edits, products, labels, min_support=2):
    titles = {(p["brand"], p["id"]): p["title"] for p in products}
    support = defaultdict(set)                                   # (field, value, word) -> edited products
    for e in edits:
        words = set(re.findall(r"[a-z\-]+", titles.get((e["brand"], e["id"]), "").lower())) - STOP
        for field, value in e["set"].items():
            for w in words:
                support[(field, value, w)].add((e["brand"], e["id"]))
    values_per_word = defaultdict(set)                           # same word fixed to different values?
    for (field, value, w) in support:
        values_per_word[(field, w)].add(value)
    out = []
    for (field, value, w), ids in sorted(support.items()):
        if len(ids) >= min_support and w not in labels[field]["keywords"]:
            out.append({"field": field, "keyword": w, "value": value, "support": len(ids),
                        "conflict": len(values_per_word[(field, w)]) > 1,   # e.g. Hood vs Stand: not a safe rule
                        "examples": sorted(titles[i] for i in ids)[:3]})
    return sorted(out, key=lambda r: -r["support"])


def main():
    brands = sorted({p.stem.rsplit("_", 1)[0] for p in (ROOT / "data" / "shop").glob("*_w2.json")})
    products = [p for b in brands for p in cl.crawl(b, 2)]
    edits = json.loads((HERE / "manual_edits.json").read_text(encoding="utf-8"))
    props = propose(edits, products, cl.LABELS)
    out = ROOT / "reports" / "rule_proposals.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] {len(edits)} manual edits -> {len(props)} rule proposals for review -> {out.relative_to(ROOT)}")
    for p in props[:5]:
        flag = "  [conflict: other edits set a different value]" if p["conflict"] else ""
        print(f"  {p['field']}: '{p['keyword']}' -> {p['value']}  (seen in {p['support']} edits){flag}")


if __name__ == "__main__":
    main()
