SELECT [date], COUNT_BIG(*) AS row_count
FROM gold.dim_date
GROUP BY [date]
HAVING COUNT_BIG(*) > 1 OR [date] IS NULL;
