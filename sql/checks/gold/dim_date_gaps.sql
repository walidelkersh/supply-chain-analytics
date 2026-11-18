WITH days AS (
    SELECT [date], LAG([date]) OVER (ORDER BY [date]) AS previous_date
    FROM gold.dim_date
)
SELECT previous_date, [date]
FROM days
WHERE DATEDIFF(DAY, previous_date, [date]) > 1;
