SELECT product_id, COUNT_BIG(*) AS row_count
FROM gold.dim_product
GROUP BY product_id
HAVING COUNT_BIG(*) > 1 OR product_id IS NULL;
