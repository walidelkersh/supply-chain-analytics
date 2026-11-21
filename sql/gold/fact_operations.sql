DROP TABLE IF EXISTS gold.fact_operations;

SELECT
    CAST(r.work_order_id AS INT) AS work_order_id,
    CAST(r.operation_sequence AS INT) AS operation_sequence,
    CAST(p.product_key AS INT) AS product_key,
    CAST(l.location_key AS INT) AS location_key,
    CAST(ss.date_key AS INT) AS scheduled_start_date_key,
    CAST(se.date_key AS INT) AS scheduled_end_date_key,
    CAST(ast.date_key AS INT) AS actual_start_date_key,
    CAST(ae.date_key AS INT) AS actual_end_date_key,
    CAST(r.actual_resource_hrs AS DECIMAL(19,4)) AS actual_resource_hours,
    CAST(r.planned_cost AS DECIMAL(19,4)) AS planned_cost,
    CAST(r.actual_cost AS DECIMAL(19,4)) AS actual_cost,
    CAST(DATEDIFF(DAY, CONVERT(DATE, r.scheduled_end_date, 121), CONVERT(DATE, r.actual_end_date, 121)) AS INT) AS days_late
INTO gold.fact_operations
FROM raw.work_order_routing AS r
LEFT JOIN gold.dim_product AS p ON CAST(r.product_id AS INT) = p.product_id
LEFT JOIN gold.dim_location AS l ON CAST(r.location_id AS INT) = l.location_id
LEFT JOIN gold.dim_date AS ss ON CONVERT(DATE, r.scheduled_start_date, 121) = ss.[date]
LEFT JOIN gold.dim_date AS se ON CONVERT(DATE, r.scheduled_end_date, 121) = se.[date]
LEFT JOIN gold.dim_date AS ast ON CONVERT(DATE, r.actual_start_date, 121) = ast.[date]
LEFT JOIN gold.dim_date AS ae ON CONVERT(DATE, r.actual_end_date, 121) = ae.[date];

ALTER TABLE gold.fact_operations ALTER COLUMN work_order_id INT NOT NULL;
ALTER TABLE gold.fact_operations ALTER COLUMN product_key INT NOT NULL;
ALTER TABLE gold.fact_operations ALTER COLUMN operation_sequence INT NOT NULL;
ALTER TABLE gold.fact_operations ADD CONSTRAINT PK_fact_operations PRIMARY KEY (work_order_id, product_key, operation_sequence);
