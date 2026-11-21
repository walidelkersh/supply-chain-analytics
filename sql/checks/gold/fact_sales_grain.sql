SELECT sales_order_id, sales_order_line_id, COUNT_BIG(*) AS row_count
FROM gold.fact_sales
GROUP BY sales_order_id, sales_order_line_id
HAVING COUNT_BIG(*) > 1 OR sales_order_id IS NULL OR sales_order_line_id IS NULL;
