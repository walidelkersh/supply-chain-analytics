SELECT vendor_id, COUNT_BIG(*) AS row_count
FROM gold.dim_vendor
GROUP BY vendor_id
HAVING COUNT_BIG(*) > 1 OR vendor_id IS NULL;
