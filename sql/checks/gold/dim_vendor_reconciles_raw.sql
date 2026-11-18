WITH raw_ids AS (
    SELECT CAST(business_entity_id AS INT) AS vendor_id, COUNT_BIG(*) AS raw_count
    FROM raw.vendor
    GROUP BY CAST(business_entity_id AS INT)
), dimension_ids AS (
    SELECT vendor_id, COUNT_BIG(*) AS dimension_count
    FROM gold.dim_vendor
    GROUP BY vendor_id
)
SELECT COALESCE(r.vendor_id, d.vendor_id) AS vendor_id, r.raw_count, d.dimension_count
FROM raw_ids AS r
FULL OUTER JOIN dimension_ids AS d ON r.vendor_id = d.vendor_id
WHERE ISNULL(r.raw_count, 0) <> 1 OR ISNULL(d.dimension_count, 0) <> 1;
