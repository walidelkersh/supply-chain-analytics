DROP TABLE IF EXISTS gold.dim_location;

SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY CAST(location_id AS INT)) AS INT) AS location_key,
    CAST(location_id AS INT) AS location_id,
    CAST(name AS NVARCHAR(50)) AS location_name,
    CAST(cost_rate AS DECIMAL(19,4)) AS cost_rate,
    CAST(availability AS DECIMAL(19,4)) AS availability_hours,
    CAST(CASE WHEN CAST(cost_rate AS DECIMAL(19,4)) > 0 THEN 1 ELSE 0 END AS BIT) AS is_work_center
INTO gold.dim_location
FROM raw.location;

ALTER TABLE gold.dim_location ALTER COLUMN location_key INT NOT NULL;
ALTER TABLE gold.dim_location ADD CONSTRAINT PK_dim_location PRIMARY KEY (location_key);
