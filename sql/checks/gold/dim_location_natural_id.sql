SELECT location_id, COUNT_BIG(*) AS row_count
FROM gold.dim_location
GROUP BY location_id
HAVING COUNT_BIG(*) > 1 OR location_id IS NULL;
