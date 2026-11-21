WITH fact_rows AS (
    SELECT COUNT_BIG(*) AS fact_count FROM gold.fact_sales
), raw_rows AS (
    SELECT COUNT_BIG(*) AS raw_count FROM raw.sales_order_detail
)
SELECT f.fact_count, r.raw_count
FROM fact_rows AS f
CROSS JOIN raw_rows AS r
WHERE f.fact_count <> r.raw_count;
