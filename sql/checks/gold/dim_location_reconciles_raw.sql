WITH raw_ids AS (
    SELECT CAST(location_id AS INT) AS location_id, COUNT_BIG(*) AS raw_count
    FROM raw.location
    GROUP BY CAST(location_id AS INT)
), dimension_ids AS (
    SELECT location_id, COUNT_BIG(*) AS dimension_count
    FROM gold.dim_location
    GROUP BY location_id
)
SELECT COALESCE(r.location_id, d.location_id) AS location_id, r.raw_count, d.dimension_count
FROM raw_ids AS r
FULL OUTER JOIN dimension_ids AS d ON r.location_id = d.location_id
WHERE ISNULL(r.raw_count, 0) <> 1 OR ISNULL(d.dimension_count, 0) <> 1;
