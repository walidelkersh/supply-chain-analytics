SELECT p.product_id
FROM gold.dim_product AS p
WHERE p.lead_time_days IS NULL
    AND EXISTS (SELECT 1 FROM gold.fact_sales AS s WHERE s.product_key = p.product_key);
