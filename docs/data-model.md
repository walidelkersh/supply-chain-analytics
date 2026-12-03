# Data model

The gold schema is a star with five fact tables around five shared dimensions, so one date or one product means the same thing on every page of the report and in every workbook.

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : order_date_key
    dim_product ||--o{ fact_sales : product_key
    dim_customer ||--o{ fact_sales : customer_key
    dim_date ||--o{ fact_purchases : order_date_key
    dim_product ||--o{ fact_purchases : product_key
    dim_vendor ||--o{ fact_purchases : vendor_key
    dim_date ||--o{ fact_work_orders : due_date_key
    dim_product ||--o{ fact_work_orders : product_key
    dim_date ||--o{ fact_operations : scheduled_start_date_key
    dim_product ||--o{ fact_operations : product_key
    dim_location ||--o{ fact_operations : location_key
    dim_date ||--o{ fact_inventory_transactions : transaction_date_key
    dim_product ||--o{ fact_inventory_transactions : product_key
```

## Tables

| Table | Rows | One row is |
|---|---|---|
| fact_sales | 121,317 | a sales order line |
| fact_purchases | 8,845 | a purchase order line |
| fact_work_orders | 72,591 | a work order |
| fact_operations | 67,131 | a step of a work order at a work center |
| fact_inventory_transactions | 113,443 | an inventory movement |
| dim_date | 1,286 | a day |
| dim_product | 504 | a product |
| dim_customer | 19,820 | a customer |
| dim_vendor | 104 | a vendor |
| dim_location | 14 | a storage area or a work center |
| product_monthly_demand | 5,712 | a product in a month, for inventory planning |

`tests/test_gold.py` asserts these counts on the real data.

## Relationships

Every relationship is many fact rows to one dimension row, in one direction. A fact has several dates, such as the order, due and ship dates of a sales line, but only one of them joins the date dimension, because a report that filtered one date through two paths would give two answers. The others stay as plain date keys.

| Fact | Date that joins dim_date | Why that one |
|---|---|---|
| fact_sales | order date | revenue is counted when the order is placed |
| fact_purchases | order date | spend is counted when the purchase order is placed |
| fact_work_orders | due date | on-time production is a promise about the due date, so it is grouped by that date |
| fact_operations | scheduled start date | a step is planned for that day |
| fact_inventory_transactions | transaction date | a movement happens on one day |

The Power BI model in `powerbi/supply-chain.SemanticModel` has the same ten tables and the same relationships, plus a `Targets` table that joins the date dimension by month and comes from `excel/targets.xlsx`. The Power Pivot model in `excel/pivot-analysis.xlsx` holds seven of the tables, which are the ones that its pivot tables use.

## Lineage

| Gold table | Built from | Raw files |
|---|---|---|
| fact_sales | the sales lines and headers, with the product, customer and date keys | SalesOrderDetail, SalesOrderHeader |
| fact_purchases | the purchase lines and headers, with the vendor, product and date keys | PurchaseOrderDetail, PurchaseOrderHeader |
| fact_work_orders | work orders and the name of their scrap reason | WorkOrder, ScrapReason |
| fact_operations | the routing steps, with the work center key | WorkOrderRouting |
| fact_inventory_transactions | inventory movements | TransactionHistory |
| dim_date | the first and last date used by any fact | all of the above |
| dim_product | products with their subcategory, category and lead time | Product, ProductSubcategory, ProductCategory, ProductVendor |
| dim_customer | customers with their territory | Customer, SalesTerritory |
| dim_vendor | vendors | Vendor |
| dim_location | locations | Location |
| product_monthly_demand | fact_sales by product and month | through fact_sales |

From the gold tables the data goes three ways. Power BI imports all of them through Power Query. In Excel, Power Query feeds the inventory planning workbook from `product_monthly_demand` and `dim_product`, and the demand forecast workbook from `fact_sales` and `dim_date`. The Power Pivot workbook loads seven tables into its own data model.

Every fact row can be followed back to its source line, because the facts keep the ids of the source rows, such as `sales_order_id` and `sales_order_line_id`, and the checks prove that each fact has exactly one row for each raw row.
