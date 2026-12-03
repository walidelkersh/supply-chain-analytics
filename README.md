<div align="center">

# Supply chain analytics

**Where does a bicycle maker lose time and money between its customers, its factory and its suppliers?**

I built a SQL Server star schema from AdventureWorks, Microsoft's sample bicycle company, and put a
Power BI report and four Excel workbooks on top of it to follow orders, production and purchasing
from 2022 to 2025.

[![Tests](https://img.shields.io/github/actions/workflow/status/walidelkersh/supply-chain-analytics/tests.yml?branch=main&label=tests&style=for-the-badge&logo=pytest&logoColor=white)](https://github.com/walidelkersh/supply-chain-analytics/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![Data](https://img.shields.io/badge/data-AdventureWorks_MIT-8b1a1a?style=for-the-badge&logo=shieldsdotio&logoColor=white)](docs/data-sources.md)

**Data and warehouse**

[![SQL Server](https://img.shields.io/badge/SQL_Server-CC2927-CC2927?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAzMiAzMiI%2BPHBhdGggZmlsbD0iI2ZmZmZmZiIgZD0iTTEwIDRIOWE1IDUgMCAwIDAtNSA1djFoNnptMTAgMGgtOHY2aDh6bS04IDhoNi44NTdhOSA5IDAgMCAwLS43NzQuMzhjLTEuNTQuODUtMy4wNzIgMi4zNDQtMy4wODMgNC40NjJWMjBoLTN6bTMgMTB2NC4xMzZjMCAuNjg3LjE2IDEuMzA5LjQyOSAxLjg2NEgxMnYtNnptNy0xOHY2aDZWOWE1IDUgMCAwIDAtNS01ek00IDEyaDZ2OEg0em0wIDEwaDZ2Nkg5YTUgNSAwIDAgMS01LTV6Ii8%2BPHBhdGggZmlsbD0iI2ZmZmZmZiIgZD0iTTI2LjE0NCAxMy4xODVjLjYyNC4xMSAxLjIxLjI2OCAxLjc0My40NjUgMS44NzYuNjk0IDMuMTExIDEuODc0IDMuMTExIDMuMjE0IDAgMi4xMzQtMy4xMzQgMy44NjQtNi45OTkgMy44NjRTMTcgMTguOTk4IDE3IDE2Ljg2NCAyMC4xMzQgMTMgMjMuOTk5IDEzYy43NDggMCAxLjQ3LjA2NSAyLjE0NS4xODUiLz48cGF0aCBmaWxsPSIjZmZmZmZmIiBkPSJNMjMuOTk5IDIyLjI3M2MyLjE0NiAwIDQuMTY2LS40NzcgNS43MDQtMS4zMjZhNyA3IDAgMCAwIDEuMjk3LS45MWwtLjAwMiA2LjFjMCAyLjEzMy0zLjEzNCAzLjg2My02Ljk5OSAzLjg2M1MxNyAyOC4yNyAxNyAyNi4xMzZ2LTYuMDk4Yy4zOTYuMzU0Ljg0LjY1OCAxLjI5NS45MDkgMS41MzguODUgMy41NTggMS4zMjYgNS43MDQgMS4zMjYiLz48L3N2Zz4%3D&logoColor=white)](sql/gold/)
[![T-SQL](https://img.shields.io/badge/T--SQL-CC2927-CC2927?style=flat-square)](sql/)
[![Star schema](https://img.shields.io/badge/star_schema-4B4B4B-4B4B4B?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI%2BPHBhdGggZD0iTTkgMTBoNnY0SDl2LTR6TTEgMWg1djRIMVYxem0xNyAwaDV2NGgtNVYxek0xIDE5aDV2NEgxdi00em0xNyAwaDV2NGgtNXYtNHpNNi4zIDQuNmwzLjIgNS0uOS41LTMuMi01IC45LS41em0xMS40IDBsLjkuNS0zLjIgNS0uOS0uNSAzLjItNXpNOS41IDE0LjRsLjkuNS0zLjIgNS0uOS0uNSAzLjItNXptNSAwbDMuMiA1LS45LjUtMy4yLTUuOS0uNXoiLz48L3N2Zz4%3D&logoColor=white)](docs/data-model.md)

**BI and reporting**

[![Power BI](https://img.shields.io/badge/Power_BI-F2C811-F2C811?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI%2BPHBhdGggZD0iTTIxIDF2MjJhMSAxIDAgMCAxLTEgMWgtMy41VjdjMC0uODI3LS42NzMtMS41LTEuNS0xLjVoLTJWMWExIDEgMCAwIDEgMS0xaDZhMSAxIDAgMCAxIDEgMXptLTYgNUg5YTEgMSAwIDAgMC0xIDF2NC41aDJjLjgyNyAwIDEuNS42NzMgMS41IDEuNXYxMUgxNlY3YTEgMSAwIDAgMC0xLTF6bS01IDZINGExIDEgMCAwIDAtMSAxdjEwYTEgMSAwIDAgMCAxIDFoN1YxM2ExIDEgMCAwIDAtMS0xeiIvPjwvc3ZnPg%3D%3D&logoColor=black)](powerbi/)
[![Power Query](https://img.shields.io/badge/Power_Query-217346-217346?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0iI2ZmZmZmZiIgZD0iTTkuNSA5LjkzN2EyIDIgMCAxIDAtMSAwdjQuMTI2YTIgMiAwIDEgMCAxIDBWMTIuNUgxM2EyLjUgMi41IDAgMCAwIDIuNS0yLjV2LS4wNzFhMiAyIDAgMSAwLTEgLjAxNlYxMGExLjUgMS41IDAgMCAxLTEuNSAxLjVIOS41eiIvPjwvc3ZnPg%3D%3D&logoColor=white)](powerbi/supply-chain.SemanticModel/definition/expressions.tmdl)
[![DAX](https://img.shields.io/badge/DAX-F2C811-F2C811?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyMCAyMCI%2BPHBhdGggZmlsbD0iIzAwMDAwMCIgZD0iTTkgMi4wMDF2NC41YTEuNSAxLjUgMCAwIDAgMS41IDEuNUgxNXY2LjVhMS41IDEuNSAwIDAgMS0xLjUgMS41aC0uMjVsLS4zNzUtLjUuODI0LTEuMWExLjUgMS41IDAgMCAwLTIuMzk5LTEuOGwtLjMuNC0uMy0uNGExLjUgMS41IDAgMCAwLTEuMi0uNiAxLjQ4IDEuNDggMCAwIDAtMS40NDcgMS4xNGwtLjEzNy0uMzg3YTEuNSAxLjUgMCAwIDAtMi44MyAwTDQuNjQ2IDE0QTMuNSAzLjUgMCAwIDAgNCAxMy4wNjhWMy41MDFhMS41IDEuNSAwIDAgMSAxLjUtMS41eiIvPjxwYXRoIGZpbGw9IiMwMDAwMDAiIGQ9Ik0xMy45NDYgMTcuOTAxQTMuOTQgMy45NCAwIDAgMCAxNyAxNC4wNjF2LTUuMDZhMSAxIDAgMCAwLTEtMXY2YTMgMyAwIDAgMS0yLjEzNyAyLjg3NCAxLjUgMS41IDAgMCAxIC4wODMgMS4wMjZNMTAgNi41MDF2LTQuMjVsNC43NSA0Ljc1SDEwLjVhLjUuNSAwIDAgMS0uNS0uNU0uMTQ2IDEzLjE0N2EuNS41IDAgMCAxIC4zNTQtLjE0NmgxYTIuNSAyLjUgMCAwIDEgMCA1aC0xYS41LjUgMCAwIDEtLjUtLjV2LTRhLjUuNSAwIDAgMSAuMTQ2LS4zNTRtLjg1NC44NTR2M2guNWExLjUgMS41IDAgMCAwIDAtM3ptNS41LTEuMjVhLjUuNSAwIDAgMSAuNDcxLjMzNGwxLjUgNC4yNWEuNS41IDAgMSAxLS45NDMuMzMybC0uMjM2LS42NjZINS43MDZsLS4yMzUuNjY2YS41LjUgMCAxIDEtLjk0My0uMzMybDEuNS00LjI1YS41LjUgMCAwIDEgLjQ3MS0uMzM0Wm0wIDItLjQ0IDEuMjVoLjg4em02LjQ5NS0xLjMyMWEuNS41IDAgMCAwLS44OTUtLjIyOUwxMSAxNC42NjhsLTEuMS0xLjQ2N2EuNS41IDAgMSAwLS44LjZsMS4yNzQgMS43LTEuMjc0IDEuN2EuNS41IDAgMSAwIC44LjZsMS4xLTEuNDY2IDEuMSAxLjQ2NmEuNS41IDAgMCAwIC44LS42bC0xLjI3Ni0xLjcgMS4yNzYtMS43YS41LjUgMCAwIDAgLjA5NS0uMzdaIi8%2BPC9zdmc%2B&logoColor=black)](powerbi/supply-chain.SemanticModel/DAXQueries/)
[![Excel](https://img.shields.io/badge/Excel-217346-217346?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI%2BPHBhdGggZD0iTTIzIDEuNXEuNDEgMCAuNy4zLjMuMjkuMy43djE5cTAgLjQxLS4zLjctLjI5LjMtLjcuM0g3cS0uNDEgMC0uNy0uMy0uMy0uMjktLjMtLjdWMThIMXEtLjQxIDAtLjctLjMtLjMtLjI5LS4zLS43VjdxMC0uNDEuMy0uN1EuNTggNiAxIDZoNVYyLjVxMC0uNDEuMy0uNy4yOS0uMy43LS4zek02IDEzLjI4bDEuNDIgMi42NmgyLjE0bC0yLjM4LTMuODcgMi4zNC0zLjhINy40NmwtMS4zIDIuNC0uMDUuMDgtLjA0LjA5LS42NC0xLjI4LS42Ni0xLjI5SDIuNTlsMi4yNyAzLjgyLTIuNDggMy44NWgyLjE2ek0xNC4yNSAyMXYtM0g3LjV2M3ptMC00LjV2LTMuNzVIMTJ2My43NXptMC01LjI1VjcuNUgxMnYzLjc1em0wLTUuMjVWM0g3LjV2M3ptOC4yNSAxNXYtM2gtNi43NXYzem0wLTQuNXYtMy43NWgtNi43NXYzLjc1em0wLTUuMjVWNy41aC02Ljc1djMuNzV6bTAtNS4yNVYzaC02Ljc1djNaIi8%2BPC9zdmc%2B&logoColor=white)](excel/)

**Engineering and quality**

[![Python](https://img.shields.io/badge/Python-3776AB-3776AB?style=flat-square&logo=python&logoColor=white)](pipeline/)
[![pytest](https://img.shields.io/badge/pytest-0A9EDC-0A9EDC?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![uv](https://img.shields.io/badge/uv-DE5FE9-DE5FE9?style=flat-square&logo=uv&logoColor=white)](uv.lock)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF-2088FF?style=flat-square&logo=githubactions&logoColor=white)](.github/workflows/tests.yml)

</div>

## What the data shows

![The Overview page, with six cards, revenue by month and on-time production by month](docs/report-overview.png)

- AdventureWorks sold $109.8M in 31,465 orders. The line falls at the end because store orders stop after April 2025 and bike orders after May 2025, so the last two months lose whole sales channels and not demand.

![The Production page, with on-time production by category, by month and by subcategory, scrap by reason and hours by work center](docs/report-production.png)

- On-time production gets worse every year. 72.1% of the work orders due in 2022 finished on time, then 70.6% in 2023, 67.5% in 2024 and 66.6% in 2025.
- Bikes are the problem. Only 44.0% of bike work orders finish by their due date, against 63.7% for components and 89.8% for parts, so the delays are in the finished products and not in the parts that go into them.

![The Procurement page, with rejection rate and spend by vendor, spend by month and the vendor table](docs/report-procurement.png)

- Supplier quality got much better. Vendors had 11.2% of the units they delivered in 2023 rejected, and only 3.4% in 2024 and 2.1% in 2025.
- Among the vendors that delivered at least 1,000 units, Anderson's Custom Bikes has the highest rejection rate, at 5.48%. I left the smaller vendors out of that ranking, because a vendor with 153 units would otherwise come first on noise.
- Purchasing grew every year, from 28 purchase orders in 2022 to 2,409 in 2025.

![The Targets page, with revenue and on-time production against the 2024 targets](docs/report-targets.png)

- Against 2024 targets that I set myself by a stated rule, revenue beat its target by 25.7% while on-time production stayed at 67.5% against a target of 72%. It looks like the company grew faster than its factory could keep up with.

The report has two more pages, [Sales](docs/report-sales.png) and [Inventory](docs/report-inventory.png).

## The Excel workbooks

Each workbook is built by Excel itself from a Python script, reads its data from SQL Server through Power Query or a Power Pivot data model, and has a Checks sheet whose results the tests read back.

- `excel/inventory-planning.xlsx` works out safety stock, reorder points and ABC classes for the 238 products that sold in 2024, with a what-if table of service level against lead time. It finds that AdventureWorks' own reorder points are far off for bought-in products. The 30 oz water bottle has a reorder point of 3 units on a 45-day vendor lead time, and its demand calls for 732 at a 95% service level.
- `excel/demand-forecast.xlsx` forecasts monthly revenue with `FORECAST.ETS`, trained on June 2022 to December 2024 and tested on January to April 2025. Its average error on those four months is 10.8%, against 42.2% for the simple forecast of the same month a year earlier. It still forecasts too low, because the business was growing faster than its history.
- `excel/pivot-analysis.xlsx` is a Power Pivot model of seven gold tables with eight DAX measures, three pivot tables and a strip of `CUBEVALUE` formulas, and every total in it is checked against SQL Server when it is built.
- `excel/targets.xlsx` holds the 2024 targets that Power BI reads for the Targets page.

![Monthly revenue with the ETS forecast and its 95% interval for the four test months](docs/forecast.png)

`tests/test_findings.py` asserts every number in this section and the one above it.

## How it is built

The 18 AdventureWorks files are loaded into SQL Server as text, and T-SQL turns them into five dimensions, five fact tables and a monthly demand table for planning. 34 SQL checks guard the result, from unique keys to totals that must add up to the source, and the tests run the whole build on GitHub with SQL Server in a container on every push. `docs/data-sources.md`, `docs/transformation-rules.md` and `docs/data-model.md` describe the sources, every rule and the model with its lineage.

## Run it

It needs SQL Server (the free Express edition is enough) with Windows sign-in on `localhost\SQLEXPRESS`, the ODBC Driver 17 for SQL Server, Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run python -m pipeline.load_raw
uv run python -m pipeline.build gold
uv run python -m pipeline.checks gold
uv run pytest
```

For another server, set `SQL_SERVER_CONNECTION` to an ODBC connection string without a database and `SQL_SERVER_DATABASE` to the database name.

`powerbi/supply-chain.pbip` opens in Power BI Desktop. Its parameters `SqlServer`, `SqlDatabase` and `TargetsWorkbook` say where the data and the targets file are.

The workbooks are committed with their data, so they open without a server. To build them again on Windows with Excel installed:

```
uv sync --group excel
uv run python -m excel.build_targets
uv run python -m excel.build_inventory_planning
uv run python -m excel.build_demand_forecast
uv run python -m excel.build_pivot_analysis
```

## Layout

```
pipeline/   download with checksums, the raw loader, the SQL runner and the check runner
sql/        the gold tables and the checks, one statement per file
powerbi/    the semantic model, six report pages and three saved DAX queries
excel/      the four workbooks and the scripts that build them
tests/      fixture tests with written-out expected rows, and tests on the real data
docs/       data sources, transformation rules, data model and lineage, screenshots
```

## What was hard

The end of the data looked like a collapse. Revenue fell from $5.2M in April 2025 to almost nothing in June, and I nearly wrote that down as a finding before I split the months by channel and saw that the stores and then the bikes simply stop. The Overview page says so under the chart now.

Excel is hard to drive from a script. Through COM it rejected or quietly ignored keyword arguments, refused to load a Power Query result straight into a table, and turned every date into 10:00 in the morning because of the time zone, which broke every exact lookup until I wrote dates as Excel's own day numbers. Its data model also does not know `COALESCE`, which Power BI accepts, so one measure failed without an error and every cube formula that touched it went blank.

The monthly charts in Power BI scrolled sideways and stopped at April 2025 until the axis was a real date axis. The setting that does that is called `Scalar` in the report files, and `Continuous`, which is what the user interface calls it, is quietly ignored.

## What is not done

- AdventureWorks is a sample, and some of it is too regular to analyse. Every sales order ships before it is due, so on-time delivery is always 100%, and the actual cost of every production step equals its planned cost, so there is no cost variance to find.
- The purchase orders have no receipt date, so I can rate vendors on rejected units but not on late deliveries.
- The report is not published. It reads SQL Server on this machine and has only been opened in Power BI Desktop.
- The targets are an exercise. The rule is in `docs/transformation-rules.md`.
- The workbooks and the Power BI parameters point at `localhost\SQLEXPRESS`, and the workbook builds only run on Windows with Excel.
- The inventory plan uses ordered units as demand over 24 months, and the lead time of a product made in house is only its manufacturing time.

## Data and license

The code is under the MIT license. The data is AdventureWorks from https://github.com/microsoft/sql-server-samples, which is also under the MIT license, and the workbooks keep a copy of it. `docs/data-sources.md` has the details.
