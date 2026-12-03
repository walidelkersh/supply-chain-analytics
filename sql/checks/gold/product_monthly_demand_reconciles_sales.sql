WITH products AS (
    SELECT DISTINCT s.product_key
    FROM gold.fact_sales AS s
    JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
    WHERE d.[year] = 2024
), sales AS (
    SELECT s.product_key, d.month_start,
           SUM(CAST(s.order_qty AS BIGINT)) AS units, SUM(s.line_amount) AS revenue
    FROM gold.fact_sales AS s
    JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
    JOIN products AS p ON s.product_key = p.product_key
    WHERE d.[date] >= '20230101' AND d.[date] < '20250101'
    GROUP BY s.product_key, d.month_start
), demand AS (
    SELECT product_key, month_start, SUM(units) AS units, SUM(revenue) AS revenue
    FROM gold.product_monthly_demand
    GROUP BY product_key, month_start
)
SELECT COALESCE(s.product_key, d.product_key) AS product_key,
       COALESCE(s.month_start, d.month_start) AS month_start,
       s.units AS sales_units, d.units AS demand_units,
       s.revenue AS sales_revenue, d.revenue AS demand_revenue
FROM sales AS s
FULL OUTER JOIN demand AS d ON s.product_key = d.product_key AND s.month_start = d.month_start
WHERE COALESCE(s.units, 0) <> COALESCE(d.units, 0)
    OR COALESCE(s.revenue, 0) <> COALESCE(d.revenue, 0)
    OR (d.product_key IS NOT NULL AND (d.units IS NULL OR d.revenue IS NULL));
