SELECT f.*
FROM gold.fact_operations AS f
LEFT JOIN gold.dim_product AS p ON f.product_key = p.product_key
LEFT JOIN gold.dim_location AS l ON f.location_key = l.location_key
LEFT JOIN gold.dim_date AS ss ON f.scheduled_start_date_key = ss.date_key
LEFT JOIN gold.dim_date AS se ON f.scheduled_end_date_key = se.date_key
LEFT JOIN gold.dim_date AS ast ON f.actual_start_date_key = ast.date_key
LEFT JOIN gold.dim_date AS ae ON f.actual_end_date_key = ae.date_key
WHERE p.product_key IS NULL
    OR l.location_key IS NULL
    OR ss.date_key IS NULL
    OR se.date_key IS NULL
    OR ast.date_key IS NULL
    OR ae.date_key IS NULL;
