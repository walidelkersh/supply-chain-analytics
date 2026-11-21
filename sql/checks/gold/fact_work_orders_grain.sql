SELECT work_order_id, COUNT_BIG(*) AS row_count
FROM gold.fact_work_orders
GROUP BY work_order_id
HAVING COUNT_BIG(*) > 1 OR work_order_id IS NULL;
