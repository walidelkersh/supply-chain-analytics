WITH products AS (
    SELECT DISTINCT s.product_key
    FROM gold.fact_sales AS s
    JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
    WHERE d.[year] = 2024
), demand AS (
    SELECT product_key, COUNT_BIG(*) AS row_count,
           COUNT(DISTINCT month_start) AS month_count,
           MIN(month_start) AS first_month, MAX(month_start) AS last_month,
           SUM(CASE WHEN DAY(month_start) <> 1 THEN 1 ELSE 0 END) AS non_month_starts
    FROM gold.product_monthly_demand
    GROUP BY product_key
)
SELECT COALESCE(p.product_key, d.product_key) AS product_key, d.row_count, d.month_count
FROM products AS p
FULL OUTER JOIN demand AS d ON p.product_key = d.product_key
WHERE p.product_key IS NULL OR d.product_key IS NULL
    OR d.row_count <> 24 OR d.month_count <> 24
    OR d.first_month <> '20230101' OR d.last_month <> '20241201'
    OR d.non_month_starts <> 0;
