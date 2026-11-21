SELECT f.*
FROM gold.fact_sales AS f
LEFT JOIN gold.dim_date AS od ON f.order_date_key = od.date_key
LEFT JOIN gold.dim_date AS dd ON f.due_date_key = dd.date_key
LEFT JOIN gold.dim_date AS sd ON f.ship_date_key = sd.date_key
LEFT JOIN gold.dim_product AS p ON f.product_key = p.product_key
LEFT JOIN gold.dim_customer AS c ON f.customer_key = c.customer_key
WHERE od.date_key IS NULL
    OR dd.date_key IS NULL
    OR sd.date_key IS NULL
    OR p.product_key IS NULL
    OR c.customer_key IS NULL;
