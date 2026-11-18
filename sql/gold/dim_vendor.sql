DROP TABLE IF EXISTS gold.dim_vendor;

SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY CAST(business_entity_id AS INT)) AS INT) AS vendor_key,
    CAST(business_entity_id AS INT) AS vendor_id,
    CAST(account_number AS NVARCHAR(15)) AS account_number,
    CAST(name AS NVARCHAR(50)) AS vendor_name,
    CAST(credit_rating AS INT) AS credit_rating,
    CAST(preferred_vendor_status AS BIT) AS is_preferred,
    CAST(active_flag AS BIT) AS is_active
INTO gold.dim_vendor
FROM raw.vendor;

ALTER TABLE gold.dim_vendor ALTER COLUMN vendor_key INT NOT NULL;
ALTER TABLE gold.dim_vendor ADD CONSTRAINT PK_dim_vendor PRIMARY KEY (vendor_key);
