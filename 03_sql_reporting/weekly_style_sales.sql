-- Weekly style performance: sales, week-over-week change, cumulative sell-through.
-- Same shape as the weekly style-sales queries I run against our internal sales views
-- (table and column names here are generic; data is synthetic).
-- Week-over-week % = (this week / last week) - 1

WITH weekly AS (
    SELECT style_id,
           category,
           week,
           SUM(sale_qty)  AS sale_qty,
           SUM(sale_amt)  AS sale_amt,
           MAX(order_qty) AS order_qty
    FROM sales
    GROUP BY style_id, category, week
),
scored AS (
    SELECT *,
           LAG(sale_qty) OVER (PARTITION BY style_id ORDER BY week)            AS prev_qty,
           SUM(sale_qty) OVER (PARTITION BY style_id ORDER BY week)            AS cum_qty
    FROM weekly
)
SELECT style_id,
       category,
       week,
       sale_qty,
       sale_amt,
       ROUND(sale_qty * 1.0 / NULLIF(prev_qty, 0) - 1, 3)  AS wow_pct,
       ROUND(cum_qty * 1.0 / order_qty, 3)                 AS sell_through,
       RANK() OVER (PARTITION BY week ORDER BY sale_amt DESC) AS amt_rank
FROM scored
WHERE week = (SELECT MAX(week) FROM weekly)
ORDER BY amt_rank;
