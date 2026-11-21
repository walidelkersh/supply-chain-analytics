WITH fact_rows AS (
    SELECT COUNT_BIG(*) AS fact_count FROM gold.fact_inventory_transactions
), raw_rows AS (
    SELECT COUNT_BIG(*) AS raw_count FROM raw.transaction_history
)
SELECT f.fact_count, r.raw_count
FROM fact_rows AS f
CROSS JOIN raw_rows AS r
WHERE f.fact_count <> r.raw_count;
