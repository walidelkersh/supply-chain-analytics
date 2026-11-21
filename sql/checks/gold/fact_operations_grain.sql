SELECT work_order_id, product_key, operation_sequence, COUNT_BIG(*) AS row_count
FROM gold.fact_operations
GROUP BY work_order_id, product_key, operation_sequence
HAVING COUNT_BIG(*) > 1 OR work_order_id IS NULL OR product_key IS NULL OR operation_sequence IS NULL;
