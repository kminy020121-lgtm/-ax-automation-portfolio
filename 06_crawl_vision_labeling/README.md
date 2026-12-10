# 06 — Crawling · Vision AI labeling · learning from manual edits

**Real work:** every week I collect new outerwear from 21 competitor brands (about 2,800 products) and
label them on the **same standard** our team uses for its own products, so the market and our line
can be compared field by field. This folder re-creates the pattern on three fictional shops.

```
crawl (shop JSON feed) -> new-in = not in last week's crawl -> label
   label: title keywords -> vision model (only for what the title can't answer) -> manual edits
   still empty -> review list (never guessed)
manual edits -> learn_from_edits.py -> rule proposals -> a person approves -> labels.json
```

| File | Role |
|---|---|
| `labels.json` | The one label standard (allowed values + keyword rules). Every source must end in these values |
| `crawl_and_label.py` | Crawl two weekly snapshots, find new-in, label, apply manual edits, list what still needs a person |
| `manual_edits.json` | Corrections a person made after looking at the photo, with the reason |
| `learn_from_edits.py` | Finds title words shared by repeated corrections and proposes them as rules (not auto-applied) |

```bash
python 06_crawl_vision_labeling/crawl_and_label.py            # rules + manual edits
python 06_crawl_vision_labeling/crawl_and_label.py --vision   # + Claude vision for vague titles
python 06_crawl_vision_labeling/learn_from_edits.py
```

Design choices worth noting:
- **New-in definition is strict:** only products added since last week's crawl. A brand's first crawl has no new-in.
- **The model never invents a value:** vision answers are kept only if they are in the allowed list.
- **Corrections become rules, with a person in the loop:** repeated fixes are proposed, a person approves.
- Live crawling (`crawl(..., live_url=...)`) must respect each site's terms and robots.txt.
