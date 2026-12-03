DROP TABLE IF EXISTS gold.dim_date;

WITH raw_dates AS (
    SELECT CONVERT(DATE, d.date_value, 121) AS [date]
    FROM raw.sales_order_header AS s
    CROSS APPLY (VALUES (s.order_date), (s.due_date), (s.ship_date)) AS d(date_value)
    UNION ALL
    SELECT CONVERT(DATE, d.date_value, 121)
    FROM raw.purchase_order_header AS p
    CROSS APPLY (VALUES (p.order_date), (p.ship_date)) AS d(date_value)
    UNION ALL
    SELECT CONVERT(DATE, due_date, 121)
    FROM raw.purchase_order_detail
    UNION ALL
    SELECT CONVERT(DATE, d.date_value, 121)
    FROM raw.work_order AS w
    CROSS APPLY (VALUES (w.start_date), (w.end_date), (w.due_date)) AS d(date_value)
    UNION ALL
    SELECT CONVERT(DATE, d.date_value, 121)
    FROM raw.work_order_routing AS r
    CROSS APPLY (VALUES (r.scheduled_start_date), (r.scheduled_end_date), (r.actual_start_date), (r.actual_end_date)) AS d(date_value)
    UNION ALL
    SELECT CONVERT(DATE, transaction_date, 121)
    FROM raw.transaction_history
), bounds AS (
    SELECT MIN([date]) AS first_date, MAX([date]) AS last_date
    FROM raw_dates
), days AS (
    SELECT first_date AS [date], last_date
    FROM bounds
    WHERE first_date IS NOT NULL
    UNION ALL
    SELECT DATEADD(DAY, 1, [date]), last_date
    FROM days
    WHERE [date] < last_date
), calendar AS (
    SELECT [date], ((DATEDIFF(DAY, CONVERT(DATE, '19000101', 112), [date]) % 7 + 7) % 7) + 1 AS weekday_number
    FROM days
)
SELECT
    CONVERT(INT, CONVERT(CHAR(8), [date], 112)) AS date_key,
    CAST([date] AS DATE) AS [date],
    CAST(YEAR([date]) AS INT) AS [year],
    CAST(DATEPART(QUARTER, [date]) AS INT) AS [quarter],
    CAST(MONTH([date]) AS INT) AS [month],
    CAST(CASE MONTH([date])
        WHEN 1 THEN N'January' WHEN 2 THEN N'February' WHEN 3 THEN N'March'
        WHEN 4 THEN N'April' WHEN 5 THEN N'May' WHEN 6 THEN N'June'
        WHEN 7 THEN N'July' WHEN 8 THEN N'August' WHEN 9 THEN N'September'
        WHEN 10 THEN N'October' WHEN 11 THEN N'November' WHEN 12 THEN N'December'
    END AS NVARCHAR(9)) AS month_name,
    DATEFROMPARTS(YEAR([date]), MONTH([date]), 1) AS month_start,
    CAST(weekday_number AS INT) AS day_of_week,
    CAST(CASE weekday_number
        WHEN 1 THEN N'Monday' WHEN 2 THEN N'Tuesday' WHEN 3 THEN N'Wednesday'
        WHEN 4 THEN N'Thursday' WHEN 5 THEN N'Friday' WHEN 6 THEN N'Saturday' WHEN 7 THEN N'Sunday'
    END AS NVARCHAR(9)) AS day_name,
    CAST(CASE WHEN weekday_number >= 6 THEN 1 ELSE 0 END AS BIT) AS is_weekend
INTO gold.dim_date
FROM calendar
OPTION (MAXRECURSION 0);

ALTER TABLE gold.dim_date ALTER COLUMN date_key INT NOT NULL;
ALTER TABLE gold.dim_date ADD CONSTRAINT PK_dim_date PRIMARY KEY (date_key);
