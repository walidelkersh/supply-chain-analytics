DROP TABLE IF EXISTS gold.dim_customer;

SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY CAST(c.customer_id AS INT)) AS INT) AS customer_key,
    CAST(c.customer_id AS INT) AS customer_id,
    CAST(c.account_number AS NVARCHAR(10)) AS account_number,
    CAST(CASE WHEN c.store_id IS NOT NULL THEN N'Store' ELSE N'Individual' END AS NVARCHAR(10)) AS customer_type,
    CAST(COALESCE(t.name, N'Unknown') AS NVARCHAR(50)) AS territory_name,
    CAST(COALESCE(t.country_region_code, N'Unknown') AS NVARCHAR(10)) AS country_region_code,
    CAST(COALESCE(t.[group], N'Unknown') AS NVARCHAR(50)) AS territory_group
INTO gold.dim_customer
FROM raw.customer AS c
LEFT JOIN raw.sales_territory AS t ON CAST(c.territory_id AS INT) = CAST(t.territory_id AS INT);

ALTER TABLE gold.dim_customer ALTER COLUMN customer_key INT NOT NULL;
ALTER TABLE gold.dim_customer ADD CONSTRAINT PK_dim_customer PRIMARY KEY (customer_key);
