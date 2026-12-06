"""Stand-in for the internal registration system (synthetic).

Two backends share one small interface, so register.py does not care which one it drives:

  search_unregistered(season) -> list of rows still waiting for registration
  save(style_no, attrs, asset)  -> register one style (the system locks it after saving)
  get(style_no)                 -> read one style back (used for the re-query check)

- SqliteRegistry : default; a local SQLite file, used by the tests.
- BrowserRegistry: RPA-style; drives mock_ui/index.html with Playwright — search, click the row,
                   fill the form, press Save, accept the confirm dialog, read the grid back.
                   This mirrors how the real tool works: the internal system has no write API
                   for this screen, so the tool uses the screen's own save flow.
"""
import json
import sqlite3
from pathlib import Path

ATTR_KEYS = ["play_season", "play_brand", "class", "gender", "player", "descriptive", "attribute_code"]
UI = Path(__file__).resolve().parent / "mock_ui" / "index.html"


class SqliteRegistry:
    def __init__(self, path, rows=None):
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        if rows is not None:
            self.con.executescript("""
                DROP TABLE IF EXISTS style_license;
                CREATE TABLE style_license (
                  style_no TEXT PRIMARY KEY, season TEXT, item TEXT, color_code TEXT,
                  registered TEXT DEFAULT 'N', locked TEXT DEFAULT 'N', attrs TEXT, asset_code TEXT);""")
            self.con.executemany(
                "INSERT INTO style_license (style_no, season, item, color_code, registered) VALUES (?,?,?,?,?)",
                [(r["style_no"], r["season"], r["item"], r["color_code"], r["registered"]) for r in rows])
            self.con.commit()

    def search_unregistered(self, season):
        cur = self.con.execute("SELECT style_no, season, item, color_code FROM style_license "
                               "WHERE season = ? AND registered = 'N' ORDER BY style_no", (season,))
        return [dict(r) for r in cur]

    def save(self, style_no, attrs, asset):
        with self.con:                                   # one transaction per record
            row = self.con.execute("SELECT locked FROM style_license WHERE style_no = ?", (style_no,)).fetchone()
            if row is None or row["locked"] == "Y":
                raise ValueError(f"{style_no}: not found or already locked")
            self.con.execute("UPDATE style_license SET registered='Y', locked='Y', attrs=?, asset_code=? "
                             "WHERE style_no=?", (json.dumps(attrs), asset, style_no))

    def get(self, style_no):
        r = self.con.execute("SELECT * FROM style_license WHERE style_no = ?", (style_no,)).fetchone()
        if r is None:
            return None
        d = dict(r)
        d["attrs"] = json.loads(d["attrs"]) if d["attrs"] else {}
        return d

    def close(self):
        self.con.close()


class BrowserRegistry:
    """Drive the mock registration screen like a person would (requires: pip install playwright
    && playwright install chromium)."""

    def __init__(self, rows, headless=True):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=headless)
        self.page = self._browser.new_page()
        self.page.on("dialog", lambda d: d.accept())     # press "Yes" on the save confirm / "OK" on alerts
        self.page.goto(UI.as_uri())
        self.page.evaluate("rows => window.seed(rows)", rows)

    def _search(self, season, status):
        self.page.select_option("#season", season)
        self.page.select_option("#status", status)
        self.page.click("#search")
        return self.page.eval_on_selector_all("#grid tbody tr", "trs => trs.map(t => ({...t.dataset}))")

    def search_unregistered(self, season):
        rows = self._search(season, "N")
        return [{"style_no": r["style"], "season": r["season"], "item": r["item"], "color_code": r["color"]} for r in rows]

    def save(self, style_no, attrs, asset):
        self.page.click(f'#grid tbody tr[data-style="{style_no}"]')
        for k in ATTR_KEYS:
            self.page.fill(f"#f-{k}", attrs[k])
        self.page.fill("#f-asset_code", asset)
        self.page.click("#save")                         # confirm dialog is accepted by the handler above
        self.page.wait_for_selector(f'#msg[data-last="{style_no}"]')   # the screen reports the saved record

    def get(self, style_no):
        return self.page.evaluate("s => window.record(s)", style_no)

    def close(self):
        self._browser.close()
        self._pw.stop()
