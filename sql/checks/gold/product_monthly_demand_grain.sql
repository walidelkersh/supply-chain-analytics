SELECT product_key, month_start, COUNT_BIG(*) AS row_count
FROM gold.product_monthly_demand
GROUP BY product_key, month_start
HAVING COUNT_BIG(*) > 1 OR product_key IS NULL OR month_start IS NULL;
