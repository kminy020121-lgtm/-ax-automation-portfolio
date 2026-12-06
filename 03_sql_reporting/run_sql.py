"""Run the weekly style SQL on the sample CSV with DuckDB and cross-check the result.

Run:  python 03_sql_reporting/run_sql.py
Out:  reports/weekly_style_sales.csv
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL = (Path(__file__).parent / "weekly_style_sales.sql").read_text(encoding="utf-8")


def run(con):
    con.execute(f"CREATE OR REPLACE VIEW sales AS SELECT * FROM read_csv_auto('{(ROOT / 'data' / 'weekly_sales.csv').as_posix()}')")
    return con.execute(SQL).fetchdf()


def verify(con, df):
    """Cross-check: the query's total for the latest week must equal a plain SUM over the raw rows."""
    raw = con.execute("SELECT SUM(sale_amt) FROM sales WHERE week = (SELECT MAX(week) FROM sales)").fetchone()[0]
    assert int(df["sale_amt"].sum()) == int(raw), "total mismatch"
    return raw


def main():
    con = duckdb.connect()
    df = run(con)
    raw = verify(con, df)
    out = ROOT / "reports" / "weekly_style_sales.csv"
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    print(f"[OK] {len(df)} styles, latest-week total {raw:,} = raw SUM (cross-check passed)")
    print(df.head(5).to_string(index=False))
    print(f"[OK] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
