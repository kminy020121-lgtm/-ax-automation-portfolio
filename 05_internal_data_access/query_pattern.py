"""Simplified pattern of how my build scripts query internal data (placeholders only).

The real command-line client, endpoint and views are internal. This file shows the structure:
build SQL from parameters -> call the internal API client -> load the saved JSON -> hand off to
the build script. It is not runnable outside the company network.
"""
import glob
import json
import os
import subprocess
import tempfile

CLI = "internal-data-cli"            # placeholder for the company's internal API client
ENDPOINT = "/api/<execute>"          # placeholder


def fetch(name: str, sql: str) -> bool:
    """Run SQL through the internal API; the client saves the result as {TMP}/<cli>/<name>_<ts>.json."""
    body = {"data_type": "list", "sql": sql}
    cmd = [CLI, "fetch", "--endpoint", ENDPOINT, "--method", "POST", "--name", name,
           "--body", json.dumps(body, ensure_ascii=False)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").returncode == 0


def latest(name: str) -> list[dict]:
    files = sorted(glob.glob(os.path.join(tempfile.gettempdir(), CLI, f"{name}_*.json")))
    with open(files[-1], encoding="utf-8") as f:
        return json.load(f)


def weekly_style_sales(season: str, styles: list[str]) -> list[dict]:
    in_clause = ",".join(f"'{s}'" for s in styles)   # style codes come from our own planning sheet
    sql = f"""
        SELECT style_id, SUM(sale_qty) AS sale_qty, SUM(sale_amt) AS sale_amt,
               MAX(cum_order_qty) AS order_qty, MAX(stock_qty) AS stock_qty
        FROM <weekly_style_sales_view>
        WHERE season = '{season}' AND style_id IN ({in_clause})
        GROUP BY style_id
    """
    if not fetch("style_sales", sql.strip()):
        raise RuntimeError("internal API call failed")
    return latest("style_sales")
