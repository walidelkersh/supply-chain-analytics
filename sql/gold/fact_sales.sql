DROP TABLE IF EXISTS gold.fact_sales;

SELECT
    CAST(d.sales_order_id AS INT) AS sales_order_id,
    CAST(d.sales_order_detail_id AS INT) AS sales_order_line_id,
    CAST(od.date_key AS INT) AS order_date_key,
    CAST(dd.date_key AS INT) AS due_date_key,
    CAST(sd.date_key AS INT) AS ship_date_key,
    CAST(p.product_key AS INT) AS product_key,
    CAST(c.customer_key AS INT) AS customer_key,
    CAST(h.online_order_flag AS BIT) AS is_online_order,
    CAST(d.order_qty AS INT) AS order_qty,
    CAST(d.unit_price AS DECIMAL(19,4)) AS unit_price,
    CAST(d.unit_price_discount AS DECIMAL(19,4)) AS unit_price_discount,
    CAST(d.line_total AS DECIMAL(19,4)) AS line_amount,
    CAST(DATEDIFF(DAY, CONVERT(DATE, h.order_date, 121), CONVERT(DATE, h.ship_date, 121)) AS INT) AS days_to_ship,
    CAST(CASE WHEN CONVERT(DATE, h.ship_date, 121) <= CONVERT(DATE, h.due_date, 121) THEN 1 ELSE 0 END AS BIT) AS is_shipped_on_time
INTO gold.fact_sales
FROM raw.sales_order_detail AS d
LEFT JOIN raw.sales_order_header AS h ON CAST(d.sales_order_id AS INT) = CAST(h.sales_order_id AS INT)
LEFT JOIN gold.dim_product AS p ON CAST(d.product_id AS INT) = p.product_id
LEFT JOIN gold.dim_customer AS c ON CAST(h.customer_id AS INT) = c.customer_id
LEFT JOIN gold.dim_date AS od ON CONVERT(DATE, h.order_date, 121) = od.[date]
LEFT JOIN gold.dim_date AS dd ON CONVERT(DATE, h.due_date, 121) = dd.[date]
LEFT JOIN gold.dim_date AS sd ON CONVERT(DATE, h.ship_date, 121) = sd.[date];

ALTER TABLE gold.fact_sales ALTER COLUMN sales_order_id INT NOT NULL;
ALTER TABLE gold.fact_sales ALTER COLUMN sales_order_line_id INT NOT NULL;
ALTER TABLE gold.fact_sales ADD CONSTRAINT PK_fact_sales PRIMARY KEY (sales_order_id, sales_order_line_id);
