"""Weekly competitor new-in tracker: crawl -> find new products -> label on one standard -> apply manual edits.

Same flow as the tracker I run every week at work (21 brands, about 2,800 products), here on
fictional shops. Sources are the JSON product feeds many shop platforms expose; the demo reads
saved snapshots from data/shop/ so it runs offline, and --live <url> reads a real feed.

Labeling order (each step only fills what the previous one left empty):
  1. title keywords (labels.json)          - cheap, explainable
  2. vision model on the product image      - optional (--vision), for vague titles
  3. manual edits (manual_edits.json)       - a person always has the last word
Anything still empty is listed for review instead of guessed.

Run:  python 06_crawl_vision_labeling/crawl_and_label.py [--vision]
Out:  reports/new_in.csv
"""
import argparse
import csv
import json
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LABELS = json.loads((HERE / "labels.json").read_text(encoding="utf-8"))["fields"]


def crawl(brand, week, live_url=None):
    """Return [{id, title, image, price}] for one brand snapshot."""
    if live_url:   # e.g. https://<shop>/products.json?limit=250  (respect the site's terms and robots.txt)
        with urllib.request.urlopen(urllib.request.Request(live_url, headers={"User-Agent": "newin-tracker-demo"}), timeout=15) as r:
            data = json.load(r)
    else:
        data = json.loads((ROOT / "data" / "shop" / f"{brand}_w{week}.json").read_text(encoding="utf-8"))
    return [{"brand": brand, "id": p["id"], "title": p["title"],
             "image": (p.get("images") or [{}])[0].get("src", ""),
             "price": p.get("variants", [{}])[0].get("price", "")} for p in data["products"]]


def new_in(this_week, last_week):
    """New = in this week's crawl and not in last week's (first crawl of a brand has no new-in)."""
    seen = {(p["brand"], p["id"]) for p in last_week}
    return [p for p in this_week if (p["brand"], p["id"]) not in seen]


def label_by_rules(title):
    words = re.findall(r"[a-z\-]+", title.lower())
    out = {}
    for field, spec in LABELS.items():
        hit = next((spec["keywords"][w] for w in words if w in spec["keywords"]), None)
        out[field] = hit or spec.get("default", "")
    return out


def label_by_vision(image_url, missing):
    """Ask a vision model only for the fields the title could not answer; keep only allowed values."""
    try:
        import anthropic
        client = anthropic.Anthropic()
        allowed = {f: LABELS[f]["values"] for f in missing}
        msg = client.messages.create(
            model="claude-opus-5-5", max_tokens=512, output_config={"effort": "low"},
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "url", "url": image_url}},
                {"type": "text", "text": "Label this outerwear product. Answer only JSON with these keys, "
                                         "each value chosen from its list or \"\" if you cannot see it: "
                                         + json.dumps(allowed)}]}])
        text = "".join(b.text for b in msg.content if b.type == "text")
        got = json.loads(text[text.find("{"): text.rfind("}") + 1])
        return {f: v for f, v in got.items() if f in allowed and v in allowed[f]}
    except Exception:
        return {}   # no credentials / image not reachable: leave it for a person


def apply_edits(rows, edits):
    idx = {(e["brand"], e["id"]): e["set"] for e in edits}
    for r in rows:
        for field, value in idx.get((r["brand"], r["id"]), {}).items():
            r[field], r["source_" + field] = value, "manual"
    return rows


def run(brands, use_vision=False):
    rows = []
    for b in brands:
        rows += new_in(crawl(b, 2), crawl(b, 1))
    for r in rows:
        labels = label_by_rules(r["title"])
        r.update(labels)
        missing = [f for f, v in labels.items() if not v]
        if use_vision and missing:
            r.update(label_by_vision(r["image"], missing))
    edits = json.loads((HERE / "manual_edits.json").read_text(encoding="utf-8"))
    rows = apply_edits(rows, edits)
    review = [r for r in rows if any(not r[f] for f in LABELS)]
    return rows, review


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vision", action="store_true", help="label vague titles from the image (needs Claude credentials)")
    args = ap.parse_args()
    brands = sorted({p.stem.rsplit("_", 1)[0] for p in (ROOT / "data" / "shop").glob("*_w1.json")})
    rows, review = run(brands, args.vision)
    out = ROOT / "reports" / "new_in.csv"
    out.parent.mkdir(exist_ok=True)
    cols = ["brand", "id", "title", "price", *LABELS]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] {len(brands)} brands -> {len(rows)} new-in products -> {out.relative_to(ROOT)}")
    hint = "" if args.vision or not review else "  (try --vision)"
    print(f"[OK] {len(review)} still need a person{hint}")
    for r in review:
        print(f"  {r['brand']} {r['id']} \"{r['title']}\" missing: {', '.join(f for f in LABELS if not r[f])}")


if __name__ == "__main__":
    main()
