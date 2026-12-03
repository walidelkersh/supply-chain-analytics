# Transformation rules

The raw tables keep the files exactly as they came, as text. Every rule below is one T-SQL statement in `sql/gold`, and `python -m pipeline.build gold` runs the files in name order, so the dimensions exist before the facts that look them up.

## Typing

Each gold table is built with `SELECT ... INTO` and every column has an explicit `CAST` or `CONVERT`, because SQL Server would otherwise guess the type from the first expression and a money column could end up as a float. Money is `DECIMAL(19,4)`, the same precision that AdventureWorks uses, dates are `DATE`, flags are `BIT`, and every table ends with a primary key on its grain, so a duplicate row stops the build instead of reaching a report.

Surrogate keys are numbered with `ROW_NUMBER()` in the order of the natural key, so the same data gives the same keys on every run.

## Dimensions

- `dim_date` has one row for every day from the earliest to the latest date that any fact uses, which is 1,286 days from 15 April 2022 to 21 October 2025. Days without a sale stay in, because a month with no orders is still a month. `day_of_week` is computed from a fixed Monday and not from the server's `DATEFIRST` setting, so it does not change with the language of the server. `month_start` is the first day of the month, and it is what the report puts on its time axis.
- `dim_product` takes the category and subcategory from their own files. The 209 products without a subcategory are parts and raw materials that are used in production and never sold, so I labelled them `Parts` instead of leaving them blank.
- `dim_product.lead_time_days` is the number of days to manufacture for a product made in house. For a product that is bought in, it is the shortest average lead time among its vendors, because a planner reorders from the vendor that can deliver first. All 76 bought-in products that appear in sales have a vendor, with lead times between 10 and 60 days.
- `dim_customer.customer_type` is `Store` when the customer has a store id and `Individual` otherwise. The territory comes from `SalesTerritory`.
- `dim_location.is_work_center` is true for the seven locations with a cost rate. The other seven are storage areas.

## Facts

| Table | One row is | Rule worth knowing |
|---|---|---|
| fact_sales | a sales order line | `line_amount` is the line total from the source, and `is_shipped_on_time` compares the ship date with the due date |
| fact_purchases | a purchase order line | keeps the units received, rejected and stocked, which is all that the data says about vendor quality |
| fact_work_orders | a work order | `is_on_time` is true when the end date is on or before the due date, and `scrap_reason` is the reason's name |
| fact_operations | one routing step of a work order | links a work order to the work center that did the step |
| fact_inventory_transactions | an inventory movement | the type W, S or P becomes `Work order`, `Sales order` or `Purchase order` |

The scrap reason is a name on the work order and not a dimension of its own, because 16 rows with one column did not earn a table.

## The planning table

`product_monthly_demand` has one row for every product that sold in 2024 and every month of 2023 and 2024, with the units and revenue of that month. That is 238 products and 5,712 rows. The months without a sale are filled with zero, because the variability of demand has to count the months when nothing sold, and a table that only held the months with sales would make a product look steadier than it is. The inventory planning workbook reads this table.

## Checks

`python -m pipeline.checks gold` runs the 34 queries in `sql/checks/gold`. Each one returns the rows that break one rule, so zero rows is a pass, and a failing run names every check that failed.

- every natural id is unique in its dimension, and every dimension has one row for each raw row
- `dim_date` has no missing day
- every subcategory belongs to its category
- every sold product has a lead time
- every fact has a unique grain, the same number of rows as its raw table, and no key that is missing from its dimension
- the line amounts of sales and purchases add up to the raw totals
- no work order scraps more than it ordered, and no purchase line rejects more than it received
- the planning table has 24 rows per product and adds up to the sales facts

## Targets

The 2024 targets in `excel/targets.xlsx` are an exercise and not AdventureWorks data. Each month's revenue target is the revenue of the same month of 2023 plus 10%, rounded to the nearest 10,000. The other targets are set a little better than what 2023 achieved: 72% on-time production against 70.6%, a 0.20% scrap rate against 0.23%, and a 5% rejection rate against 11.2%. `excel/build_targets.py` writes the file from SQL Server, and `tests/test_targets.py` checks every target against the rule.
