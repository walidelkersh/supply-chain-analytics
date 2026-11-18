WITH raw_ids AS (
    SELECT CAST(customer_id AS INT) AS customer_id, COUNT_BIG(*) AS raw_count
    FROM raw.customer
    GROUP BY CAST(customer_id AS INT)
), dimension_ids AS (
    SELECT customer_id, COUNT_BIG(*) AS dimension_count
    FROM gold.dim_customer
    GROUP BY customer_id
)
SELECT COALESCE(r.customer_id, d.customer_id) AS customer_id, r.raw_count, d.dimension_count
FROM raw_ids AS r
FULL OUTER JOIN dimension_ids AS d ON r.customer_id = d.customer_id
WHERE ISNULL(r.raw_count, 0) <> 1 OR ISNULL(d.dimension_count, 0) <> 1;
