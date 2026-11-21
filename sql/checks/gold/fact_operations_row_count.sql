WITH fact_rows AS (
    SELECT COUNT_BIG(*) AS fact_count FROM gold.fact_operations
), raw_rows AS (
    SELECT COUNT_BIG(*) AS raw_count FROM raw.work_order_routing
)
SELECT f.fact_count, r.raw_count
FROM fact_rows AS f
CROSS JOIN raw_rows AS r
WHERE f.fact_count <> r.raw_count;
