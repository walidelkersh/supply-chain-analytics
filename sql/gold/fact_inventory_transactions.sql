DROP TABLE IF EXISTS gold.fact_inventory_transactions;

SELECT
    CAST(t.transaction_id AS INT) AS transaction_id,
    CAST(d.date_key AS INT) AS transaction_date_key,
    CAST(p.product_key AS INT) AS product_key,
    CAST(CASE t.transaction_type
        WHEN 'W' THEN N'Work order'
        WHEN 'S' THEN N'Sales order'
        WHEN 'P' THEN N'Purchase order'
    END AS NVARCHAR(14)) AS transaction_type,
    CAST(t.reference_order_id AS INT) AS reference_order_id,
    CAST(t.reference_order_line_id AS INT) AS reference_order_line_id,
    CAST(t.quantity AS INT) AS quantity,
    CAST(t.actual_cost AS DECIMAL(19,4)) AS actual_cost
INTO gold.fact_inventory_transactions
FROM raw.transaction_history AS t
LEFT JOIN gold.dim_product AS p ON CAST(t.product_id AS INT) = p.product_id
LEFT JOIN gold.dim_date AS d ON CONVERT(DATE, t.transaction_date, 121) = d.[date];

ALTER TABLE gold.fact_inventory_transactions ALTER COLUMN transaction_id INT NOT NULL;
ALTER TABLE gold.fact_inventory_transactions ADD CONSTRAINT PK_fact_inventory_transactions PRIMARY KEY (transaction_id);
