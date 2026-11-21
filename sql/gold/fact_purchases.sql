DROP TABLE IF EXISTS gold.fact_purchases;

SELECT
    CAST(d.purchase_order_id AS INT) AS purchase_order_id,
    CAST(d.purchase_order_detail_id AS INT) AS purchase_order_line_id,
    CAST(od.date_key AS INT) AS order_date_key,
    CAST(dd.date_key AS INT) AS due_date_key,
    CAST(sd.date_key AS INT) AS ship_date_key,
    CAST(v.vendor_key AS INT) AS vendor_key,
    CAST(p.product_key AS INT) AS product_key,
    CAST(d.order_qty AS INT) AS order_qty,
    CAST(d.unit_price AS DECIMAL(19,4)) AS unit_price,
    CAST(d.line_total AS DECIMAL(19,4)) AS line_amount,
    CAST(d.received_qty AS DECIMAL(19,4)) AS received_qty,
    CAST(d.rejected_qty AS DECIMAL(19,4)) AS rejected_qty,
    CAST(d.stocked_qty AS DECIMAL(19,4)) AS stocked_qty
INTO gold.fact_purchases
FROM raw.purchase_order_detail AS d
LEFT JOIN raw.purchase_order_header AS h ON CAST(d.purchase_order_id AS INT) = CAST(h.purchase_order_id AS INT)
LEFT JOIN gold.dim_vendor AS v ON CAST(h.vendor_id AS INT) = v.vendor_id
LEFT JOIN gold.dim_product AS p ON CAST(d.product_id AS INT) = p.product_id
LEFT JOIN gold.dim_date AS od ON CONVERT(DATE, h.order_date, 121) = od.[date]
LEFT JOIN gold.dim_date AS dd ON CONVERT(DATE, d.due_date, 121) = dd.[date]
LEFT JOIN gold.dim_date AS sd ON CONVERT(DATE, h.ship_date, 121) = sd.[date];

ALTER TABLE gold.fact_purchases ALTER COLUMN purchase_order_id INT NOT NULL;
ALTER TABLE gold.fact_purchases ALTER COLUMN purchase_order_line_id INT NOT NULL;
ALTER TABLE gold.fact_purchases ADD CONSTRAINT PK_fact_purchases PRIMARY KEY (purchase_order_id, purchase_order_line_id);
