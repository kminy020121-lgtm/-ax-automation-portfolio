# 07 — AI rule files: packaging a standard so everyone's AI follows it

**Real work:** I packaged my team's design system as rule files an AI coding agent reads, plus an
install script, and distributed it to the team. Whoever builds a report, the output follows the same
standard. The rules here are a generic example, not the company design system.

| File | Role |
|---|---|
| `rules/report-design.md` | The standard, written for an AI: locked rules, tokens, number formats, a final self-check |
| `install.py` | One command copies the rules into a project and points its `CLAUDE.md` at them (idempotent) |
| `check_html.py` | Checks a finished HTML file against the locked rules — the rule file says what to do, the checker proves it was done |

```bash
python 07_ai_rule_files/install.py path/to/project
python 07_ai_rule_files/check_html.py reports/weekly_report.html
```

The same idea applies to any operating standard: write the criteria down once, in a form both people
and AI can follow, then check the output against it instead of trusting it.
