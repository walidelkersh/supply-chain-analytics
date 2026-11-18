WITH expected AS (
    SELECT
        CAST(p.product_id AS INT) AS product_id,
        CASE WHEN p.product_subcategory_id IS NULL THEN N'Parts' ELSE s.name END AS subcategory,
        CASE WHEN p.product_subcategory_id IS NULL THEN N'Parts' ELSE c.name END AS category
    FROM raw.product AS p
    LEFT JOIN raw.product_subcategory AS s ON CAST(p.product_subcategory_id AS INT) = CAST(s.product_subcategory_id AS INT)
    LEFT JOIN raw.product_category AS c ON CAST(s.product_category_id AS INT) = CAST(c.product_category_id AS INT)
)
SELECT p.product_id, p.subcategory, p.category, e.subcategory AS raw_subcategory, e.category AS raw_category
FROM gold.dim_product AS p
JOIN expected AS e ON p.product_id = e.product_id
WHERE p.subcategory <> e.subcategory OR p.category <> e.category
    OR p.subcategory IS NULL OR p.category IS NULL
    OR e.subcategory IS NULL OR e.category IS NULL;
