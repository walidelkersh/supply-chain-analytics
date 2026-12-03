DROP TABLE IF EXISTS gold.product_monthly_demand;

WITH products AS (
    SELECT DISTINCT s.product_key
    FROM gold.fact_sales AS s
    JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
    WHERE d.[year] = 2024
), months AS (
    SELECT DATEADD(MONTH, n.month_number, CONVERT(DATE, '20230101', 112)) AS month_start
    FROM (VALUES (0), (1), (2), (3), (4), (5), (6), (7), (8), (9), (10), (11),
                 (12), (13), (14), (15), (16), (17), (18), (19), (20), (21), (22), (23)) AS n(month_number)
), sales AS (
    SELECT s.product_key, d.month_start,
           SUM(CAST(s.order_qty AS BIGINT)) AS units, SUM(s.line_amount) AS revenue
    FROM gold.fact_sales AS s
    JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
    WHERE d.[date] >= '20230101' AND d.[date] < '20250101'
    GROUP BY s.product_key, d.month_start
)
-- Variability must count the months with no demand.
SELECT
    CAST(p.product_key AS INT) AS product_key,
    CAST(m.month_start AS DATE) AS month_start,
    COALESCE(s.units, 0) AS units,
    CAST(COALESCE(s.revenue, 0) AS DECIMAL(19,4)) AS revenue
INTO gold.product_monthly_demand
FROM products AS p
CROSS JOIN months AS m
LEFT JOIN sales AS s ON p.product_key = s.product_key AND m.month_start = s.month_start;

ALTER TABLE gold.product_monthly_demand ALTER COLUMN product_key INT NOT NULL;
ALTER TABLE gold.product_monthly_demand ALTER COLUMN month_start DATE NOT NULL;
ALTER TABLE gold.product_monthly_demand ADD CONSTRAINT PK_product_monthly_demand PRIMARY KEY (product_key, month_start);
