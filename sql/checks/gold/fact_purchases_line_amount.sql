WITH fact_amount AS (
    SELECT COALESCE(SUM(line_amount), 0) AS fact_total FROM gold.fact_purchases
), raw_amount AS (
    SELECT COALESCE(SUM(CAST(line_total AS DECIMAL(19,4))), 0) AS raw_total FROM raw.purchase_order_detail
)
SELECT f.fact_total, r.raw_total
FROM fact_amount AS f
CROSS JOIN raw_amount AS r
WHERE f.fact_total <> r.raw_total;
