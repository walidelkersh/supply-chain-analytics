DROP TABLE IF EXISTS gold.fact_work_orders;

SELECT
    CAST(w.work_order_id AS INT) AS work_order_id,
    CAST(p.product_key AS INT) AS product_key,
    CAST(sd.date_key AS INT) AS start_date_key,
    CAST(ed.date_key AS INT) AS end_date_key,
    CAST(dd.date_key AS INT) AS due_date_key,
    CAST(w.order_qty AS INT) AS order_qty,
    CAST(w.stocked_qty AS INT) AS stocked_qty,
    CAST(w.scrapped_qty AS INT) AS scrapped_qty,
    -- A 16-row scrap-reason lookup does not warrant its own dimension.
    CAST(s.name AS NVARCHAR(50)) AS scrap_reason,
    CAST(DATEDIFF(DAY, CONVERT(DATE, w.due_date, 121), CONVERT(DATE, w.end_date, 121)) AS INT) AS days_late,
    CAST(CASE WHEN CONVERT(DATE, w.end_date, 121) <= CONVERT(DATE, w.due_date, 121) THEN 1 ELSE 0 END AS BIT) AS is_on_time
INTO gold.fact_work_orders
FROM raw.work_order AS w
LEFT JOIN gold.dim_product AS p ON CAST(w.product_id AS INT) = p.product_id
LEFT JOIN raw.scrap_reason AS s ON CAST(w.scrap_reason_id AS INT) = CAST(s.scrap_reason_id AS INT)
LEFT JOIN gold.dim_date AS sd ON CONVERT(DATE, w.start_date, 121) = sd.[date]
LEFT JOIN gold.dim_date AS ed ON CONVERT(DATE, w.end_date, 121) = ed.[date]
LEFT JOIN gold.dim_date AS dd ON CONVERT(DATE, w.due_date, 121) = dd.[date];

ALTER TABLE gold.fact_work_orders ALTER COLUMN work_order_id INT NOT NULL;
ALTER TABLE gold.fact_work_orders ADD CONSTRAINT PK_fact_work_orders PRIMARY KEY (work_order_id);
