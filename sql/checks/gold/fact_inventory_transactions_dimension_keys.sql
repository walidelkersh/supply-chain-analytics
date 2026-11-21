SELECT f.*
FROM gold.fact_inventory_transactions AS f
LEFT JOIN gold.dim_date AS d ON f.transaction_date_key = d.date_key
LEFT JOIN gold.dim_product AS p ON f.product_key = p.product_key
WHERE d.date_key IS NULL
    OR p.product_key IS NULL;
