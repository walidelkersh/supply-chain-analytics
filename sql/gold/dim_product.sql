DROP TABLE IF EXISTS gold.dim_product;

SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY CAST(p.product_id AS INT)) AS INT) AS product_key,
    CAST(p.product_id AS INT) AS product_id,
    CAST(p.product_number AS NVARCHAR(25)) AS product_number,
    CAST(p.name AS NVARCHAR(50)) AS product_name,
    -- Products without a subcategory are components and raw materials, not sold products.
    CAST(CASE WHEN p.product_subcategory_id IS NULL THEN N'Parts' ELSE s.name END AS NVARCHAR(50)) AS subcategory,
    CAST(CASE WHEN p.product_subcategory_id IS NULL THEN N'Parts' ELSE c.name END AS NVARCHAR(50)) AS category,
    CAST(p.make_flag AS BIT) AS is_made_in_house,
    CAST(p.finished_goods_flag AS BIT) AS is_finished_good,
    CAST(p.color AS NVARCHAR(15)) AS color,
    CAST(p.standard_cost AS DECIMAL(19,4)) AS standard_cost,
    CAST(p.list_price AS DECIMAL(19,4)) AS list_price,
    CAST(p.safety_stock_level AS INT) AS safety_stock_level,
    CAST(p.reorder_point AS INT) AS reorder_point,
    CAST(p.days_to_manufacture AS INT) AS days_to_manufacture,
    CASE WHEN CAST(p.make_flag AS BIT) = 1 THEN CAST(p.days_to_manufacture AS INT)
         ELSE v.lead_time_days END AS lead_time_days,
    CAST(p.product_line AS NVARCHAR(2)) AS product_line,
    CAST(p.class AS NVARCHAR(2)) AS class,
    CONVERT(DATE, p.sell_start_date, 121) AS sell_start_date,
    CONVERT(DATE, p.sell_end_date, 121) AS sell_end_date
INTO gold.dim_product
FROM raw.product AS p
LEFT JOIN raw.product_subcategory AS s ON CAST(p.product_subcategory_id AS INT) = CAST(s.product_subcategory_id AS INT)
LEFT JOIN raw.product_category AS c ON CAST(s.product_category_id AS INT) = CAST(c.product_category_id AS INT)
LEFT JOIN (
    -- A planner reorders from the vendor that can deliver first.
    SELECT CAST(product_id AS INT) AS product_id, MIN(CAST(average_lead_time AS INT)) AS lead_time_days
    FROM raw.product_vendor
    GROUP BY CAST(product_id AS INT)
) AS v ON CAST(p.product_id AS INT) = v.product_id;

ALTER TABLE gold.dim_product ALTER COLUMN product_key INT NOT NULL;
ALTER TABLE gold.dim_product ADD CONSTRAINT PK_dim_product PRIMARY KEY (product_key);
