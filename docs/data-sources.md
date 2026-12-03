# Data sources

Every row in this project comes from AdventureWorks, the sample company that Microsoft publishes with SQL Server. It is a bicycle maker that buys parts from vendors, builds bikes and components in its own work centers, and sells to stores and to people online, which is why it is one of the few open datasets that covers sales, purchasing and production for the same business.

## Where the files come from

The files are the tab-separated exports in Microsoft's sample repository, https://github.com/microsoft/sql-server-samples, under `samples/databases/adventure-works/oltp-install-script`. The repository is under the MIT license. The download is pinned to one commit, `1346b94fab23bfa7edfdb32afae52282ddc3bfaa`, and `pipeline/source.py` holds the SHA-256 of every file, because a sample that changed under me would change every number in these documents without telling me.

None of the files are committed. `python -m pipeline.load_raw` downloads them into `data/raw`, checks each checksum, and stops if one does not match.

## The 18 files

Only 18 files from that folder are loaded, the ones that the star schema needs.

| File | Rows | What it holds |
|---|---|---|
| SalesOrderHeader | 31,465 | one sales order |
| SalesOrderDetail | 121,317 | one line of a sales order |
| Customer | 19,820 | a customer, either a store or a person |
| SalesTerritory | 10 | the sales territories |
| Product | 504 | every product, from bikes to single bearings |
| ProductSubcategory | 37 | product subcategories |
| ProductCategory | 4 | product categories |
| PurchaseOrderHeader | 4,012 | one purchase order to a vendor |
| PurchaseOrderDetail | 8,845 | one line of a purchase order, with the units received and rejected |
| Vendor | 104 | the vendors |
| ProductVendor | 460 | which vendor sells which product, with its average lead time |
| ShipMethod | 5 | the shipping methods |
| WorkOrder | 72,591 | one production order, with its due date and the units scrapped |
| WorkOrderRouting | 67,131 | one step of a work order at a work center |
| ScrapReason | 16 | why units were scrapped |
| Location | 14 | storage areas and work centers |
| TransactionHistory | 113,443 | every inventory movement from July 2024 to August 2025 |
| ProductInventory | 1,069 | the stock of each product at each location |

`tests/test_load_raw.py` asserts each of these counts against the loaded tables.

I left out the person, address and credit card files. The customer analysis only needs the territory and whether a customer is a store, and I would rather not load names and card numbers that the project never uses, even fake ones.

## How the files arrive in SQL Server

Each file lands in the `raw` schema of a database called `supply_chain`, one table per file, with every column stored as text and empty fields stored as NULL. I kept the raw layer as text because typing a column is a decision, and I wanted every one of those decisions to sit in the SQL of the next layer where it can be read and tested.

## Targets

The targets on the Targets page are not AdventureWorks data. They are an exercise that I set by a stated rule, and they live in `excel/targets.xlsx`, which `docs/transformation-rules.md` explains.
