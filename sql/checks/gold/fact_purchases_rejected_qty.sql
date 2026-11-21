SELECT purchase_order_id, purchase_order_line_id, rejected_qty, received_qty
FROM gold.fact_purchases
WHERE rejected_qty > received_qty;
