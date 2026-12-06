"""Weekly report pipeline: collect -> aggregate -> summarize (LLM) -> HTML report -> deliver.

Same flow as the weekly customer-feedback report I automated at work (about 92% less time
than building it by hand), here on synthetic data.

- Summary: uses Claude if credentials are set (ANTHROPIC_API_KEY or `ant auth login`);
  otherwise a rule-based summary, so the demo always runs.
- Delivery: posts to WEBHOOK_URL if set (e.g. a team messenger incoming webhook); otherwise dry-run.

Run:  python 03_report_pipeline/pipeline.py
Out:  reports/weekly_report.html
"""
import csv
import html
import json
import os
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collect(week):
    with open(ROOT / "data" / "voc.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if int(r["week"]) == week]


def aggregate(rows):
    by_topic = defaultdict(Counter)
    for r in rows:
        by_topic[r["topic"]][r["sentiment"]] += 1
    top_neg = Counter(r["comment"] for r in rows if r["sentiment"] == "negative").most_common(3)
    return {"total": len(rows), "by_topic": {t: dict(c) for t, c in by_topic.items()}, "top_negative": top_neg}


def rule_summary(stats):
    worst = max(stats["by_topic"].items(), key=lambda kv: kv[1].get("negative", 0))
    return (f"{stats['total']} comments this week. Topic with most negative comments: {worst[0]} "
            f"({worst[1].get('negative', 0)} negative). Most frequent complaint: \"{stats['top_negative'][0][0]}\".")


def llm_summary(stats):
    """Three-sentence summary for merchandisers. Falls back to the rule summary on any problem."""
    try:
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=1024,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content":
                       "Summarize this weekly customer-feedback data for a merchandising team in 3 short sentences: "
                       "main issue, what is going well, one action to check.\n\n" + json.dumps(stats, ensure_ascii=False)}],
        )
        if msg.stop_reason == "refusal":
            return rule_summary(stats), "rule-based (model declined)"
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        return text, "Claude"
    except Exception as e:  # no SDK, no credentials, network: the report still goes out
        return rule_summary(stats), f"rule-based ({type(e).__name__})"


def render(week, stats, summary, source):
    rows = "".join(f"<tr><td>{html.escape(t)}</td><td>{c.get('positive', 0)}</td><td>{c.get('negative', 0)}</td></tr>"
                   for t, c in sorted(stats["by_topic"].items()))
    neg = "".join(f"<li>{html.escape(t)} ({n})</li>" for t, n in stats["top_negative"])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Weekly feedback report — W{week}</title>
<style>body{{font-family:Inter,Arial,sans-serif;max-width:720px;margin:40px auto;color:#1f2937}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #e5e7eb;padding:6px 8px;text-align:left}}
.sum{{background:#f9fafb;border:1px solid #e5e7eb;border-radius:12px;padding:16px}}</style></head><body>
<h1>Weekly feedback report — W{week}</h1>
<div class="sum"><b>Summary</b> <small>({html.escape(source)})</small><p>{html.escape(summary)}</p></div>
<h2>By topic</h2><table><tr><th>Topic</th><th>Positive</th><th>Negative</th></tr>{rows}</table>
<h2>Top complaints</h2><ul>{neg}</ul></body></html>"""


def deliver(week, summary, path):
    url = os.environ.get("WEBHOOK_URL")
    text = f"Weekly feedback report W{week} is ready.\n{summary}\n{path.name}"
    if not url:
        print("[DRY-RUN] would post to team messenger:\n  " + text.replace("\n", "\n  "))
        return False
    req = urllib.request.Request(url, data=json.dumps({"text": text}).encode(), headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10)
    print("[OK] posted to webhook")
    return True


def main(week=8):
    stats = aggregate(collect(week))
    summary, source = llm_summary(stats)
    out = ROOT / "reports" / "weekly_report.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(week, stats, summary, source), encoding="utf-8")
    print(f"[OK] {out.relative_to(ROOT)}  (summary: {source})")
    deliver(week, summary, out)


if __name__ == "__main__":
    main()
