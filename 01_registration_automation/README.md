# 01 · Guideline-driven registration automation

**The real task.** New apparel styles have to be registered in an internal system with the attribute
and asset codes that a licensor's guideline requires (season, brand, class, gender, product type, team
logo …). It was done by hand, style by style, on the system's screen.

**What I built.** I turned the guideline into rules and automated the entry on the screen:

| Guideline | Rule in `rules.json` |
|---|---|
| Gender follows the style code | 2nd character of the style number → Adult / Women / Men |
| Product type follows the item | item code → descriptive (winter pants, style number ending in 6 → fleece pants) |
| One attribute code per type and gender | `descriptive|gender` → attribute code |
| Team logo follows the color | first 2 digits of the color code → team asset code |
| Apparel only | caps, bags, shoes, socks … are skipped and only counted |

**How a run is kept safe.**

1. **Preview** — every unregistered style is decided as *register*, *skip* or *review*, and written to
   `reports/registration_preview.csv` before anything is saved.
2. **Pilot** — one style is saved and read back. Any difference stops the run.
3. **Batch** — the rest are saved through the screen's own save flow (confirm dialog included).
4. **Verify** — every planned style is re-queried and compared with the plan; the remaining unregistered
   count must equal *skipped + review*.

Styles the rules cannot decide (unknown gender code, a women-only item marked adult, a color with no team
logo) are **never saved** — they go to a person.

```
$ python 01_registration_automation/register.py
[1 preview] 27S: 62 unregistered -> register 42, skip 14, review 6  (registration_preview.csv)
[2 pilot] 7AJP0201 saved and read back OK
[3 batch] saved 42 styles
[4 verify] OK: 42/42 match the plan, 20 still unregistered (expected 20: skipped + review)
           review -> 7XJP0141: unknown gender code 'X'
           ...
```

**Backends.** `registry.py` has two stand-ins for the internal system behind one interface:

- `SqliteRegistry` (default, used by the tests)
- `BrowserRegistry` — RPA style: Playwright opens `mock_ui/index.html`, searches unregistered styles,
  clicks each row, fills the form, presses Save, accepts the confirm dialog and reads the result back.
  The real screen has no write API, so the real tool also works through the screen.

```
pip install playwright && playwright install chromium
python 01_registration_automation/register.py --backend browser --show
```

All codes, teams and style numbers here are synthetic. The real guideline, codes and system are internal.
