# AX Automation Portfolio — Minyoung Kang

Code samples for the **[CPLB] Operations Process Automation (AX)** application.

I work as an apparel merchandiser (MD) at F&F (MLB). Since April 2026 I have used **Claude Code** and
**Python** to plan, build and deploy 18 internal dashboards and tools (9 used team-wide). This repository
re-creates the core patterns of that work **on synthetic data**. Production code and data are internal
and are not included.

| Folder | What it shows | Skills |
|---|---|---|
| `01_registration_automation/` | Registers new styles in a system following a licensor's guideline: rules decide the codes, then preview → one pilot record → batch → re-query check. Styles the rules cannot decide go to a person. Optional Playwright backend drives a mock screen (RPA) | Python, rule design, RPA, verification |
| `02_consistency_check/` | Compares product data (category, fabric, fiber content, fill) between two systems that use different formats, with field rules kept in `rules.json`, and outputs only the rows a reviewer must fix | Python, rule design, data validation |
| `03_sql_reporting/` | Weekly style performance query (window functions: week-over-week %, cumulative sell-through, rank) run with DuckDB and cross-checked against raw totals. `review_store.sql` is the PostgreSQL schema behind the shared review app (rules + change history + done marks) | SQL, PostgreSQL schema design, transactions |
| `04_report_pipeline/` | Collect → LLM classification (fixed label list in the prompt, answers outside it rejected) → aggregate → LLM summary → HTML report → messenger webhook. Falls back to rules when no LLM is available | Python, Claude API, prompt design, automation |
| `05_internal_data_access/` | How Claude Code, connected through MCP to the company's data knowledge graph, finds and queries internal data (simplified, placeholders only) | MCP, API integration, Claude Code workflow |
| `06_crawl_vision_labeling/` | Weekly competitor new-in tracker: crawl shop feeds → new-in vs last week → label on one standard (title rules → vision model → manual edits) → repeated corrections proposed as new rules | Python, crawling, Vision AI, rule learning |
| `07_ai_rule_files/` | A team standard packaged as AI rule files + one-command installer + a checker that proves the output follows the rules | AI agent configuration, standardization |
| `08_ai_training/` | Outline of the AI / automation sessions I ran for teammates | Training |
| `09_excel_consolidation/` | Scattered Excel files (renamed sheets, moved/duplicated headers, mixed names, double-counted region codes, two currencies) → cleaning rules as data → one dataset → one dashboard, with total = sum-of-parts verification | Python, data cleansing, Excel, verification |
| `tests/` | Tests for the registration rules and run order, the checker, the SQL cross-check and the pipeline | Testing |

## Run

```bash
pip install -r requirements.txt
python generate_sample_data.py                 # synthetic data -> data/
python 01_registration_automation/register.py  # --backend browser: drive the mock screen
python 02_consistency_check/check_master_data.py
python 03_sql_reporting/run_sql.py
python 04_report_pipeline/pipeline.py          # optional: ANTHROPIC_API_KEY, WEBHOOK_URL
python 06_crawl_vision_labeling/crawl_and_label.py   # --vision: label vague titles from the image
python 06_crawl_vision_labeling/learn_from_edits.py
python 07_ai_rule_files/install.py path/to/project
python 07_ai_rule_files/check_html.py reports/weekly_report.html
python 09_excel_consolidation/make_sample_excels.py
python 09_excel_consolidation/consolidate.py
python -m pytest tests                         # or: python tests/test_demos.py
```

Sample output (01): `62 unregistered -> register 42, skip 14, review 6` → pilot OK → `42/42 match the plan`.

Sample output (02): `checked 120 products -> 21 need review` — split by field (fiber content, category,
fill type, missing rows, fabric).

## How these map to the real work

- **01 ↔ license registration automation (in use).** New apparel styles must be registered in an
  internal system with the attribute and asset codes a licensor's guideline requires. I turned the
  guideline into rules and automated entry on the system's screen with the same preview → pilot → batch →
  re-query order; non-apparel items are skipped and ambiguous styles are confirmed by a person before saving.
- **02 ↔ cross-system check app (in production, team-shared).** Our product lifecycle system and our
  internal planning sheet describe the same products in different formats. I built a shared app that
  compares them field by field with per-item matching rules. Reviewers fix only the flagged rows, and
  their rules and progress are stored in PostgreSQL (`review_store.sql`).
- **03 ↔ weekly sales dashboards.** Weekly style queries against internal sales views, followed by a
  verification step (total = sum of parts) before anything is shared.
- **04 ↔ weekly customer-feedback report.** Data collection, LLM summary and classification by product
  group, automatic delivery to the team messenger every week. Report production time fell by about 92%.
- **05 ↔ internal data access.** Claude Code connected through MCP to the company data knowledge graph;
  SQL queries and total = sum-of-parts checks before sharing.
- **06 ↔ competitor tracker and market labeling.** Crawling and Vision AI classification of about 2,800
  products from 21 brands every week on the same standard as our own products; teammates' manual
  corrections are analyzed and generalized into rules.
- **07 ↔ team design system as AI rule files.** Distributed to the team with an install script.
- **09 ↔ consolidated dashboards.** Planning RAW, sales, order and labeling Excel files merged into team
  dashboards with one source per metric; upload a new RAW file and the server rebuilds the dashboard.
- **08 ↔ AI training.** Sessions for teammates as part of the company-wide AX effort.

| Claim in my resume / portfolio | Where to see the pattern |
|---|---|
| 18 tools and dashboards built with Claude Code (9 team-shared) | whole repository (patterns, not the internal tools) |
| System registration automation (preview → pilot → batch → re-query) | `01_registration_automation/` |
| Cross-system check app, review time about 1.5 h → 10 min | `02_consistency_check/`, `03_sql_reporting/review_store.sql` |
| SQL queries with total / sub-total checks | `03_sql_reporting/` |
| VOC report: LLM summary · classification, about 92% less time | `04_report_pipeline/` |
| MCP connection to internal data | `05_internal_data_access/` |
| Crawling · Vision AI, 21 brands · about 2,800 products weekly | `06_crawl_vision_labeling/` |
| AI rule files packaging the team design system | `07_ai_rule_files/` |
| AI / automation training for teammates | `08_ai_training/` |
| Scattered Excel data consolidated into one dashboard, one source per metric, data cleansing | `09_excel_consolidation/` |

## Notes

- All data in `data/` is generated by `generate_sample_data.py` (fixed seed). It contains no company information.
- Built with Claude Code. I design the logic, rules and checks, review the output, and run the tools in daily work.
