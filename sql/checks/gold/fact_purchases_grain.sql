SELECT purchase_order_id, purchase_order_line_id, COUNT_BIG(*) AS row_count
FROM gold.fact_purchases
GROUP BY purchase_order_id, purchase_order_line_id
HAVING COUNT_BIG(*) > 1 OR purchase_order_id IS NULL OR purchase_order_line_id IS NULL;
