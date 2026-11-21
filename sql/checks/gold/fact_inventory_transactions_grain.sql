SELECT transaction_id, COUNT_BIG(*) AS row_count
FROM gold.fact_inventory_transactions
GROUP BY transaction_id
HAVING COUNT_BIG(*) > 1 OR transaction_id IS NULL;
