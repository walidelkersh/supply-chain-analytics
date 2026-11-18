SELECT customer_id, COUNT_BIG(*) AS row_count
FROM gold.dim_customer
GROUP BY customer_id
HAVING COUNT_BIG(*) > 1 OR customer_id IS NULL;
