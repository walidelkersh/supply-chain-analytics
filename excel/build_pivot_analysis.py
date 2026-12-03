from contextlib import closing
from pathlib import Path

import win32com.client

from pipeline.db import connect


CONNECTION = (
    r"OLEDB;Provider=MSOLEDBSQL;Data Source=localhost\SQLEXPRESS;"
    "Initial Catalog=supply_chain;Integrated Security=SSPI;Trust Server Certificate=True"
)

NUMBER_FORMATS = {
    "money": "$#,##0.00",
    "count": "#,##0",
    "quantity": "#,##0.00",
    "rate": "0.00%",
}

MEASURES = (
    ("Revenue", "fact_sales", "SUM(fact_sales[line_amount])", "money",
     "Sales line amounts, excluding header tax and freight."),
    ("Orders", "fact_sales", "DISTINCTCOUNT(fact_sales[sales_order_id])", "count",
     "Distinct sales orders in the current filter context."),
    ("Purchase Spend", "fact_purchases", "SUM(fact_purchases[line_amount])", "money",
     "Purchase order line amounts, excluding header tax and freight."),
    ("Units Received", "fact_purchases", "SUM(fact_purchases[received_qty])", "quantity",
     "Total units received, including rejected units."),
    ("Rejection Rate", "fact_purchases",
     "DIVIDE(SUM(fact_purchases[rejected_qty]), [Units Received])", "rate",
     "Rejected units divided by received units; blank when no units were received."),
    ("Work Orders", "fact_work_orders", "COUNTROWS(fact_work_orders)", "count",
     "Work orders in the current filter context, grouped by due date."),
    ("On-Time Production %", "fact_work_orders",
     "DIVIDE(CALCULATE(COUNTROWS(fact_work_orders), fact_work_orders[is_on_time] = TRUE()), [Work Orders])", "rate",
     "Work orders completed by their due date divided by all work orders; blank with no work orders."),
    ("Scrap Rate", "fact_work_orders",
     "DIVIDE(SUM(fact_work_orders[scrapped_qty]), SUM(fact_work_orders[order_qty]))", "rate",
     "Scrapped units divided by ordered production units; blank with no ordered units."),
)


def sql_totals():
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        # SQL Server divides DECIMAL(38,4) sums at six decimal places, below the rate tolerance.
        cursor.execute("""
            SELECT s.revenue AS [Revenue], s.orders AS [Orders],
                   p.spend AS [Purchase Spend], p.received AS [Units Received],
                   CAST(p.rejected AS FLOAT) / NULLIF(p.received, 0) AS [Rejection Rate],
                   w.work_orders AS [Work Orders],
                   CAST(w.on_time AS FLOAT) / NULLIF(w.work_orders, 0) AS [On-Time Production %],
                   CAST(w.scrapped AS FLOAT) / NULLIF(w.ordered, 0) AS [Scrap Rate]
            FROM (
                SELECT SUM(line_amount) AS revenue, COUNT(DISTINCT sales_order_id) AS orders
                FROM gold.fact_sales
            ) AS s
            CROSS JOIN (
                SELECT SUM(line_amount) AS spend, SUM(received_qty) AS received,
                       SUM(rejected_qty) AS rejected
                FROM gold.fact_purchases
            ) AS p
            CROSS JOIN (
                SELECT COUNT_BIG(*) AS work_orders,
                       COUNT_BIG(CASE WHEN is_on_time = 1 THEN 1 END) AS on_time,
                       SUM(CAST(scrapped_qty AS BIGINT)) AS scrapped,
                       SUM(CAST(order_qty AS BIGINT)) AS ordered
                FROM gold.fact_work_orders
            ) AS w
        """)
        totals = dict(zip((column[0] for column in cursor.description), cursor.fetchone()))
    missing = [name for name, value in totals.items() if value is None]
    if missing:
        raise ValueError(f"SQL totals are blank; cannot verify: {missing}")
    return totals


def add_pivot(workbook, sheet, name, rows, columns, measures):
    # CreatePivotTable fails through COM unless its sheet is the active one.
    sheet.Activate()
    cache = workbook.PivotCaches().Create(2, workbook.Connections("ThisWorkbookDataModel"), 6)
    pivot = cache.CreatePivotTable(sheet.Range("A3"), name)
    for orientation, fields in ((1, rows), (2, columns)):
        for position, field in enumerate(fields, start=1):
            cube_field = pivot.CubeFields(field)
            cube_field.Orientation = orientation
            cube_field.Position = position
    # The header cell shows the pivot field's caption, which defaults to the source column name.
    for axis in (pivot.RowFields, pivot.ColumnFields):
        for index in range(1, axis.Count + 1):
            axis(index).Caption = axis(index).Name.split(".")[-1].strip("[]").replace("_", " ").capitalize()
    for measure in measures:
        # Model measures carry their own format; setting NumberFormat on an OLAP data field crashed Excel.
        pivot.AddDataField(pivot.CubeFields(f"[Measures].[{measure}]"))
    pivot.RowAxisLayout(1)
    return pivot


def main():
    expected = sql_totals()
    excel = win32com.client.DispatchEx("Excel.Application")
    workbook = None
    try:
        excel.Visible = False
        excel.DisplayAlerts = False
        workbook = excel.Workbooks.Add(-4167)
        sheets = {}
        for position, name in enumerate((
            "Read me", "KPIs", "Vendors", "Production", "Sales", "Checks",
        )):
            sheet = workbook.Worksheets(1) if position == 0 else workbook.Worksheets.Add()
            sheet.Name = name
            sheets[name] = sheet
        for name in reversed(tuple(sheets)):
            # Worksheets.Add ignores After through COM, so order the finished sheets explicitly.
            sheets[name].Move(workbook.Worksheets(1))
        excel.Calculation = -4135

        for table in (
            "dim_date", "dim_product", "dim_customer", "dim_vendor",
            "fact_sales", "fact_purchases", "fact_work_orders",
        ):
            workbook.Connections.Add2(
                table, "", CONNECTION, f'"supply_chain"."gold"."{table}"', 3, True, False,
            )
        model = workbook.Model
        model.Refresh()
        excel.CalculateUntilAsyncQueriesDone()
        for fact, column, dimension, key in (
            ("fact_sales", "order_date_key", "dim_date", "date_key"),
            ("fact_purchases", "order_date_key", "dim_date", "date_key"),
            ("fact_work_orders", "due_date_key", "dim_date", "date_key"),
            ("fact_sales", "product_key", "dim_product", "product_key"),
            ("fact_purchases", "product_key", "dim_product", "product_key"),
            ("fact_work_orders", "product_key", "dim_product", "product_key"),
            ("fact_sales", "customer_key", "dim_customer", "customer_key"),
            ("fact_purchases", "vendor_key", "dim_vendor", "vendor_key"),
        ):
            relationship = model.ModelRelationships.Add(
                model.ModelTables(fact).ModelTableColumns(column),
                model.ModelTables(dimension).ModelTableColumns(key),
            )
            if not relationship.Active:
                raise ValueError(f"Inactive relationship: {fact}.{column} -> {dimension}.{key}")

        formats = {
            "money": model.ModelFormatCurrency,
            "count": model.ModelFormatWholeNumber,
            "quantity": model.ModelFormatDecimalNumber,
            "rate": model.ModelFormatPercentageNumber,
        }
        for kind in ("money", "quantity", "rate"):
            formats[kind].DecimalPlaces = 2
        formats["count"].UseThousandSeparator = True
        formats["quantity"].UseThousandSeparator = True
        for name, table, dax, kind, description in MEASURES:
            model.ModelMeasures.Add(name, model.ModelTables(table), dax, formats[kind], description)

        read_me = sheets["Read me"]
        explanations = (
            "Power Pivot analysis: sales, vendor quality and production performance.",
            "This workbook uses an Excel data model (Power Pivot) loaded from the SQL Server gold star schema.",
            r"Source: localhost\SQLEXPRESS, database supply_chain, schema gold; Windows authentication.",
            "KPIs shows eight overall measures and yearly Revenue, On-Time Production % and Rejection Rate for 2022 to 2025.",
            "Vendors ranks vendors by rejection rate; Production groups category and subcategory; Sales shows revenue by year and category.",
            "Refresh with Data > Refresh All. The SQL Server must be available and your Windows account must have read access.",
            "Find the connections in Data > Queries & Connections. The PivotTables and cube formulas use ThisWorkbookDataModel.",
            "Sales and purchases use order dates; production uses due dates. Product filters apply to all three facts.",
            "Revenue and Purchase Spend sum line amounts, excluding header tax and freight. Orders counts distinct sales orders.",
            "Rejection Rate = rejected / received units; Scrap Rate = scrapped / ordered production units.",
            "On-Time Production % counts work orders completed on or before their due date, divided by all work orders.",
            "Rates use totals rather than averages of row percentages; a zero denominator returns blank.",
            "Checks compares model totals with SQL totals captured at build time; refresh does not update those expected values.",
            "Rebuild the workbook to capture new SQL expectations after the source changes. Do not change the source during a build.",
        )
        read_me.Range(f"A1:A{len(explanations)}").Value = tuple((text,) for text in explanations)
        read_me.Columns("A").ColumnWidth = 115
        read_me.UsedRange.WrapText = True
        read_me.UsedRange.Rows.AutoFit()

        kpis = sheets["KPIs"]
        kpis.Range("A1:H1").Value = (tuple(measure[0] for measure in MEASURES),)
        for column, (name, _, _, kind, _) in enumerate(MEASURES, start=1):
            cell = kpis.Cells(2, column)
            cell.Formula = f'=CUBEVALUE("ThisWorkbookDataModel","[Measures].[{name}]")'
            cell.NumberFormat = NUMBER_FORMATS[kind]
        kpis.Range("A2:H2").Font.Size = 16
        kpis.Range("A5:D5").Value = (("Year", "Revenue", "On-Time Production %", "Rejection Rate"),)
        kpis.Range("A5:D5").Font.Bold = True
        for row, year in enumerate(range(2022, 2026), start=6):
            kpis.Cells(row, 1).Formula = f'=CUBEMEMBER("ThisWorkbookDataModel","[dim_date].[year].&[{year}]")'
            kpis.Cells(row, 1).NumberFormat = "0"
            for column, name, kind in (
                (2, "Revenue", "money"), (3, "On-Time Production %", "rate"),
                (4, "Rejection Rate", "rate"),
            ):
                cell = kpis.Cells(row, column)
                cell.Formula = f'=CUBEVALUE("ThisWorkbookDataModel","[Measures].[{name}]",$A{row})'
                cell.NumberFormat = NUMBER_FORMATS[kind]
        kpis.Columns("A:H").ColumnWidth = 24

        vendors = add_pivot(
            workbook, sheets["Vendors"], "VendorsPivot", ("[dim_vendor].[vendor_name]",), (),
            ("Units Received", "Rejection Rate", "Purchase Spend"),
        )
        # A vendor with a few hundred units would top the ranking on noise, as it did in Power BI.
        # 10 is xlValueIsGreaterThanOrEqualTo.
        vendors.RowFields(1).PivotFilters.Add2(10, vendors.DataFields(1), 1000)
        vendors.RowFields(1).AutoSort(2, vendors.DataFields(2).SourceName)
        add_pivot(
            workbook, sheets["Production"], "ProductionPivot",
            ("[dim_product].[category]", "[dim_product].[subcategory]"), (),
            ("Work Orders", "On-Time Production %", "Scrap Rate"),
        )
        add_pivot(
            workbook, sheets["Sales"], "SalesPivot", ("[dim_date].[year]",),
            ("[dim_product].[category]",), ("Revenue",),
        )
        for name, title in (
            ("Vendors", "Vendor receipts, rejection rate and purchase spend"),
            ("Production", "Production performance by category and subcategory"),
            ("Sales", "Revenue by order year and product category"),
        ):
            sheets[name].Range("A1").Value = title
            sheets[name].Columns("A:B").ColumnWidth = 32
            sheets[name].Columns("C:H").ColumnWidth = 24
            sheets[name].Rows(3).Font.Bold = True

        checks = sheets["Checks"]
        checks.Range("A1:E1").Value = (("Measure", "SQL expected (at build)", "Model actual", "Tolerance", "Pass"),)
        for row, (name, _, _, kind, _) in enumerate(MEASURES, start=2):
            checks.Cells(row, 1).Value = name
            checks.Cells(row, 2).Value = float(expected[name])
            checks.Cells(row, 3).Formula = f'=CUBEVALUE("ThisWorkbookDataModel","[Measures].[{name}]")'
            checks.Range(f"B{row}:C{row}").NumberFormat = NUMBER_FORMATS[kind]
            checks.Cells(row, 4).Value = {"money": 0.01, "count": 0, "quantity": 1e-9, "rate": 1e-9}[kind]
            checks.Cells(row, 4).NumberFormat = "0.#########"
            checks.Cells(row, 5).Formula = (
                f'=AND(ISNUMBER(B{row}),ISNUMBER(C{row}),'
                f'IF(D{row}=0,B{row}=C{row},ABS(B{row}-C{row})<D{row}))'
            )
        checks.Range("A11").Value = "All checks pass"
        checks.Range("E11").Formula = "=AND(E2:E9)"
        checks.Rows(11).Font.Bold = True
        checks.Columns("A:C").ColumnWidth = 28
        checks.Columns("D:E").ColumnWidth = 18

        excel.Calculation = -4105
        excel.CalculateFullRebuild()
        excel.CalculateUntilAsyncQueriesDone()
        excel.Calculate()
        if checks.Range("E11").Value is not True:
            failed = [checks.Cells(row, 1).Value for row in range(2, 10) if checks.Cells(row, 5).Value is not True]
            raise ValueError(f"Power Pivot workbook checks failed: {failed}")
        for name, sheet in sheets.items():
            sheet.UsedRange.Font.Name = "Calibri"
            sheet.Rows(1).Font.Bold = True
            sheet.Rows(1).WrapText = True
            sheet.Rows(1).RowHeight = 34
            sheet.Activate()
            excel.ActiveWindow.SplitColumn = 0
            excel.ActiveWindow.SplitRow = 3 if name in ("Vendors", "Production", "Sales") else 1
            excel.ActiveWindow.FreezePanes = True
        sheets["Read me"].Activate()
        workbook.SaveAs(str(Path(__file__).with_name("pivot-analysis.xlsx").resolve()), 51)
    finally:
        try:
            if workbook is not None:
                workbook.Close(False)
        finally:
            excel.Quit()


if __name__ == "__main__":
    main()
