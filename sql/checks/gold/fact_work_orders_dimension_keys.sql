SELECT f.*
FROM gold.fact_work_orders AS f
LEFT JOIN gold.dim_product AS p ON f.product_key = p.product_key
LEFT JOIN gold.dim_date AS sd ON f.start_date_key = sd.date_key
LEFT JOIN gold.dim_date AS ed ON f.end_date_key = ed.date_key
LEFT JOIN gold.dim_date AS dd ON f.due_date_key = dd.date_key
WHERE p.product_key IS NULL
    OR sd.date_key IS NULL
    OR ed.date_key IS NULL
    OR dd.date_key IS NULL;
