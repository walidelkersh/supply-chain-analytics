WITH raw_ids AS (
    SELECT CAST(product_id AS INT) AS product_id, COUNT_BIG(*) AS raw_count
    FROM raw.product
    GROUP BY CAST(product_id AS INT)
), dimension_ids AS (
    SELECT product_id, COUNT_BIG(*) AS dimension_count
    FROM gold.dim_product
    GROUP BY product_id
)
SELECT COALESCE(r.product_id, d.product_id) AS product_id, r.raw_count, d.dimension_count
FROM raw_ids AS r
FULL OUTER JOIN dimension_ids AS d ON r.product_id = d.product_id
WHERE ISNULL(r.raw_count, 0) <> 1 OR ISNULL(d.dimension_count, 0) <> 1;
