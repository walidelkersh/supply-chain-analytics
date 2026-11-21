SELECT work_order_id, scrapped_qty, order_qty
FROM gold.fact_work_orders
WHERE scrapped_qty > order_qty;
