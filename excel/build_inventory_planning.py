from pathlib import Path

import win32com.client


DEMAND_QUERY = r'''let
    // Change these two values for another SQL Server or database.
    Server = "localhost\SQLEXPRESS",
    Database = "supply_chain",
    Source = Sql.Database(Server, Database),
    MonthlyDemand = Source{[Schema="gold", Item="product_monthly_demand"]}[Data],
    DemandColumns = Table.SelectColumns(MonthlyDemand, {"product_key", "month_start", "units", "revenue"})
in
    DemandColumns'''

PRODUCTS_QUERY = r'''let
    // Change these two values for another SQL Server or database.
    Server = "localhost\SQLEXPRESS",
    Database = "supply_chain",
    Source = Sql.Database(Server, Database),
    ProductDimension = Source{[Schema="gold", Item="dim_product"]}[Data],
    SoldProducts = Table.SelectRows(ProductDimension, each List.Contains(Demand[product_key], [product_key])),
    ProductColumns = Table.SelectColumns(SoldProducts, {"product_key", "product_name", "category", "subcategory", "lead_time_days", "standard_cost", "safety_stock_level", "reorder_point"})
in
    ProductColumns'''

PLAN_COLUMNS = (
    ("Product key", "0", 13),
    ("Product name", None, 42),
    ("Category", None, 20),
    ("Average monthly units", "#,##0.00", 23),
    ("Monthly std dev", "#,##0.00", 20),
    ("Daily demand", "#,##0.00", 18),
    ("Daily std dev", "#,##0.00", 18),
    ("Lead time days", "0", 18),
    ("Z", "0.0000", 12),
    ("Safety stock", "#,##0", 18),
    ("Reorder point", "#,##0", 18),
    ("Revenue 2023-2024", "$#,##0.00", 23),
    ("Cumulative revenue share", "0.00%", 24),
    ("ABC class", None, 14),
    ("Safety stock value", "$#,##0.00", 23),
    ("AdventureWorks reorder point", "#,##0", 28),
    ("Difference from AdventureWorks reorder point", "+#,##0;-#,##0;0", 32),
)


def load_query(workbook, sheet, name, formula):
    workbook.Queries.Add(Name=name, Formula=formula)
    source = (
        "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;"
        f'Location={name};Extended Properties=""'
    )
    # An automated Excel refuses ListObjects.Add with a Power Query source, but accepts a QueryTable.
    query = sheet.QueryTables.Add(source, sheet.Range("$A$1"), f"SELECT * FROM [{name}]")
    query.BackgroundQuery = False
    query.SaveData = True
    if not query.Refresh(False):
        raise ValueError(f"Power Query refresh did not complete: {name}")
    if query.ResultRange.Rows.Count < 2:
        raise ValueError(f"Power Query returned no rows: {name}")
    table = sheet.ListObjects.Add(1, query.ResultRange, None, 1)
    table.Name = name
    table.TableStyle = "TableStyleMedium2"
    return table


def main():
    excel = win32com.client.DispatchEx("Excel.Application")
    workbook = None
    try:
        excel.Visible = False
        excel.DisplayAlerts = False
        workbook = excel.Workbooks.Add(-4167)
        sheets = {}
        for position, name in enumerate((
            "Read me", "Inputs", "Summary", "What-if", "Plan", "Demand", "Products", "Checks",
        )):
            sheet = workbook.Worksheets(1) if position == 0 else workbook.Worksheets.Add(
                After=workbook.Worksheets(workbook.Worksheets.Count)
            )
            sheet.Name = name
            sheets[name] = sheet
        for name in reversed(tuple(sheets)):
            # Worksheets.Add ignores the After keyword through COM, so put the sheets in order here.
            sheets[name].Move(workbook.Worksheets(1))
        excel.Calculation = -4135

        read_me = sheets["Read me"]
        explanations = (
            "Inventory planning for products sold in 2024, using monthly demand from 2023 and 2024.",
            "Data comes from SQL Server through Power Query. Refresh with Data > Refresh All.",
            "Demand reads gold.product_monthly_demand; Products reads gold.dim_product for those products.",
            "Change the server and database at the top of both queries to use another SQL Server.",
            "Average monthly demand includes months with no orders. Daily demand is monthly demand / Days per month.",
            "Daily demand standard deviation is monthly sample standard deviation / square root of Days per month.",
            "Safety stock = Z x daily demand standard deviation x square root of lead time, rounded up to whole units.",
            "Z comes from the selected service level using the standard normal distribution.",
            "Reorder point = daily demand x lead time + safety stock, rounded up to whole units.",
            "Lead time is the product lead time plus the input change, with a minimum of one day.",
            "Plan reads service level and lead time change through the linked cells on What-if so Excel can run its data table.",
            "ABC uses share of 2023-2024 revenue, ranked from highest revenue to lowest.",
            "A: up to the first 80% cumulative revenue; B: up to 95%; C: the rest. Inputs change these cut-offs.",
            "Equal revenues share a cumulative percentage, including all tied products.",
            "Limits: 24 months of history; in-house lead time is manufacturing days only.",
            "Demand is order quantity, not true consumption. The monthly-to-daily conversion is an approximation.",
            "Plan rows are set when this workbook is built. Rebuild if a refresh changes the product list; see Checks.",
            "Requires Excel with Power Query, XLOOKUP, FILTER, SORTBY, CHOOSECOLS and TAKE.",
        )
        read_me.Range(f"A1:A{len(explanations)}").Value = tuple((text,) for text in explanations)
        read_me.Columns("A").ColumnWidth = 115
        read_me.UsedRange.WrapText = True
        read_me.UsedRange.Rows.AutoFit()

        inputs = sheets["Inputs"]
        inputs.Range("A1:B1").Value = (("Input", "Value"),)
        for row, (label, name, value, number_format) in enumerate((
            ("Service level", "ServiceLevel", 0.95, "0%"),
            ("Lead time change (days)", "LeadTimeChange", 0, "+0;-0;0"),
            ("A class cut-off", "ClassACutoff", 0.80, "0%"),
            ("B class cut-off", "ClassBCutoff", 0.95, "0%"),
            ("Days per month", "DaysPerMonth", 30.4, "0.0"),
        ), start=2):
            inputs.Cells(row, 1).Value = label
            cell = inputs.Cells(row, 2)
            cell.Value = value
            cell.NumberFormat = number_format
            cell.Interior.Color = 0xE6F0FA
            workbook.Names.Add(Name=name, RefersTo=f"='Inputs'!$B${row}")
            # xlValidateCustom, xlValidAlertStop, xlBetween: Excel's COM call wants them by position.
            cell.Validation.Add(7, 1, 1, {
                "ServiceLevel": "=AND(ISNUMBER(B2),B2>=0.5,B2<1)",
                "LeadTimeChange": "=ISNUMBER(B3)",
                "ClassACutoff": "=AND(ISNUMBER(B4),B4>0,B4<B5)",
                "ClassBCutoff": "=AND(ISNUMBER(B5),B5>B4,B5<=1)",
                "DaysPerMonth": "=AND(ISNUMBER(B6),B6>0)",
            }[name])
            cell.Validation.ShowError = True
        inputs.Columns("A").ColumnWidth = 30
        inputs.Columns("B").ColumnWidth = 18

        scenarios = sheets["What-if"]
        scenarios.Range("A1").Value = "Total safety stock value by service level and lead time"
        scenarios.Range("C2").Value = "Service level (across)"
        scenarios.Range("A3").Value = "Lead time change (days, down)"
        scenarios.Range("B3").Formula2 = "=Summary!$B$7"
        scenarios.Range("B3").NumberFormat = "$#,##0.00"
        scenarios.Range("C3:F3").Value = ((0.90, 0.95, 0.98, 0.99),)
        scenarios.Range("C3:F3").NumberFormat = "0%"
        scenarios.Range("B4:B8").Value = ((-5,), (0,), (5,), (10,), (15,))
        scenarios.Range("B4:B8").NumberFormat = "+0;-0;0"
        scenarios.Range("C4:F8").NumberFormat = "$#,##0.00"
        scenarios.Range("A10").Value = "Linked model inputs; edit the shaded cells on Inputs"
        scenarios.Range("A11").Value = "Service level"
        scenarios.Range("B11").Formula2 = "=ServiceLevel"
        scenarios.Range("B11").NumberFormat = "0%"
        scenarios.Range("A12").Value = "Lead time change (days)"
        scenarios.Range("B12").Formula2 = "=LeadTimeChange"
        scenarios.Range("B12").NumberFormat = "+0;-0;0"
        scenarios.Columns("A").ColumnWidth = 55
        scenarios.Columns("B:F").ColumnWidth = 22
        scenarios.Range("B3:F3").Font.Bold = True
        scenarios.Range("B4:B8").Font.Bold = True

        demand = load_query(workbook, sheets["Demand"], "Demand", DEMAND_QUERY)
        products = load_query(workbook, sheets["Products"], "Products", PRODUCTS_QUERY)
        excel.CalculateUntilAsyncQueriesDone()
        for table, formats, widths in (
            (demand, ("0", "yyyy-mm", "#,##0", "$#,##0.00"), (14, 15, 18, 23)),
            (products, ("0", None, None, None, "0", "$#,##0.00", "#,##0", "#,##0"),
             (14, 42, 20, 25, 20, 20, 22, 20)),
        ):
            for column, number_format, width in zip(table.ListColumns, formats, widths):
                if number_format:
                    column.DataBodyRange.NumberFormat = number_format
                column.Range.ColumnWidth = width

        plan_sheet = sheets["Plan"]
        # shortcut: Plan membership is fixed at build time, rebuild when a refresh changes the product cohort.
        product_count = products.ListRows.Count
        plan_sheet.Range("A1:Q1").Value = (tuple(column[0] for column in PLAN_COLUMNS),)
        plan = plan_sheet.ListObjects.Add(1, plan_sheet.Range(f"A1:Q{product_count + 1}"), None, 1)
        plan.Name = "Plan"
        plan.TableStyle = "TableStyleMedium2"
        product_keys = products.ListColumns("product_key").DataBodyRange.Value
        plan.ListColumns("Product key").DataBodyRange.Value = product_keys
        formulas = {
            "Product name": "=XLOOKUP([@[Product key]],Products[product_key],Products[product_name])",
            "Category": "=XLOOKUP([@[Product key]],Products[product_key],Products[category])",
            "Average monthly units": "=AVERAGEIFS(Demand[units],Demand[product_key],[@[Product key]])",
            "Monthly std dev": "=STDEV.S(FILTER(Demand[units],Demand[product_key]=[@[Product key]]))",
            "Daily demand": "=[@[Average monthly units]]/DaysPerMonth",
            "Daily std dev": "=[@[Monthly std dev]]/SQRT(DaysPerMonth)",
            "Lead time days": "=MAX(1,XLOOKUP([@[Product key]],Products[product_key],Products[lead_time_days])+'What-if'!$B$12)",
            "Z": "=NORM.S.INV('What-if'!$B$11)",
            "Safety stock": "=ROUNDUP([@Z]*[@[Daily std dev]]*SQRT([@[Lead time days]]),0)",
            "Reorder point": "=ROUNDUP([@[Daily demand]]*[@[Lead time days]]+[@[Safety stock]],0)",
            "Revenue 2023-2024": "=SUMIFS(Demand[revenue],Demand[product_key],[@[Product key]])",
            "Cumulative revenue share": '=SUMIFS(Plan[Revenue 2023-2024],Plan[Revenue 2023-2024],">="&[@[Revenue 2023-2024]])/SUM(Plan[Revenue 2023-2024])',
            "ABC class": '=IF([@[Cumulative revenue share]]<=ClassACutoff,"A",IF([@[Cumulative revenue share]]<=ClassBCutoff,"B","C"))',
            "Safety stock value": "=[@[Safety stock]]*XLOOKUP([@[Product key]],Products[product_key],Products[standard_cost])",
            "AdventureWorks reorder point": "=XLOOKUP([@[Product key]],Products[product_key],Products[reorder_point])",
            "Difference from AdventureWorks reorder point": "=[@[Reorder point]]-[@[AdventureWorks reorder point]]",
        }
        for name, formula in formulas.items():
            plan.ListColumns(name).DataBodyRange.Formula2 = formula
        for name, number_format, width in PLAN_COLUMNS:
            column = plan.ListColumns(name)
            if number_format:
                column.DataBodyRange.NumberFormat = number_format
            column.Range.ColumnWidth = width
        excel.CalculateFullRebuild()
        plan.Sort.SortFields.Clear()
        plan.Sort.SortFields.Add(Key=plan.ListColumns("Revenue 2023-2024").Range, SortOn=0, Order=2)
        plan.Sort.Header = 1
        plan.Sort.Apply()

        summary = sheets["Summary"]
        summary.Range("A1:D1").Value = (("ABC class", "Products", "Revenue share", "Average lead time (days)"),)
        for row, abc_class in enumerate(("A", "B", "C"), start=2):
            summary.Cells(row, 1).Value = abc_class
            summary.Cells(row, 2).Formula2 = f"=COUNTIFS(Plan[ABC class],A{row})"
            summary.Cells(row, 3).Formula2 = f"=SUMIFS(Plan[Revenue 2023-2024],Plan[ABC class],A{row})/SUM(Plan[Revenue 2023-2024])"
            summary.Cells(row, 4).Formula2 = f'=IFERROR(AVERAGEIFS(Plan[Lead time days],Plan[ABC class],A{row}),0)'
        summary.Range("B2:B4").NumberFormat = "#,##0"
        summary.Range("C2:C4").NumberFormat = "0.00%"
        summary.Range("D2:D4").NumberFormat = "0.0"
        summary.Range("A7").Value = "Total safety stock value"
        summary.Range("B7").Formula2 = "=SUM(Plan[Safety stock value])"
        summary.Range("B7").NumberFormat = "$#,##0.00"
        summary.Range("A7:B7").Font.Bold = True
        summary.Range("B7").Font.Size = 16
        summary.Range("A10").Value = "10 largest absolute reorder point differences"
        summary.Range("A11:E11").Value = ((
            "Product key", "Product name", "Reorder point", "AdventureWorks reorder point", "Difference",
        ),)
        summary.Range("A12").Formula2 = (
            "=TAKE(SORTBY(CHOOSECOLS(Plan[#Data],1,2,11,16,17),"
            "ABS(Plan[Difference from AdventureWorks reorder point]),-1),10)"
        )
        summary.Range("A12:A21").NumberFormat = "0"
        summary.Range("C12:D21").NumberFormat = "#,##0"
        summary.Range("E12:E21").NumberFormat = "+#,##0;-#,##0;0"
        for column, width in zip("ABCDE", (32, 42, 20, 30, 20)):
            summary.Columns(column).ColumnWidth = width
        summary.Range("A11:E11").Font.Bold = True
        summary.Range("A11:E11").WrapText = True
        summary.Rows(11).RowHeight = 32

        checks = sheets["Checks"]
        checks.Range("A1:B1").Value = (("Check", "Pass"),)
        for row, (label, formula) in enumerate((
            ("Every lead time is at least 1 day", "=AND(COUNT(Plan[Lead time days])=ROWS(Plan[Product key]),MIN(Plan[Lead time days])>=1)"),
            ("No safety stock below zero", "=AND(COUNT(Plan[Safety stock])=ROWS(Plan[Product key]),MIN(Plan[Safety stock])>=0)"),
            ("ABC classes cover every product", '=SUM(COUNTIFS(Plan[ABC class],{"A","B","C"}))=ROWS(Plan[Product key])'),
            ("Last product cumulative revenue share is 1", "=INDEX(Plan[Cumulative revenue share],ROWS(Plan[Product key]))=1"),
            ("Plan has as many rows as Products", "=ROWS(Plan[#Data])=ROWS(Products[#Data])"),
            ("Demand has 24 rows per product", "=ROWS(Demand[#Data])=24*ROWS(Products[#Data])"),
            ("Every product appears in Plan exactly once", "=AND(COUNTIFS(Plan[Product key],Products[product_key])=1)"),
        ), start=2):
            checks.Cells(row, 1).Value = label
            checks.Cells(row, 2).Formula2 = formula
        checks.Range("A9").Value = "All checks pass"
        checks.Range("B9").Formula2 = "=AND(B2:B8)"
        checks.Columns("A").ColumnWidth = 55
        checks.Columns("B").ColumnWidth = 18

        scenarios.Activate()
        # Excel requires data table input cells on the same sheet as the table.
        scenarios.Range("B3:F8").Table(RowInput=scenarios.Range("B11"), ColumnInput=scenarios.Range("B12"))
        excel.Calculation = -4105
        excel.CalculateFullRebuild()
        if checks.Range("B9").Value is not True:
            raise ValueError("Inventory planning workbook checks failed")
        for sheet in sheets.values():
            sheet.UsedRange.Font.Name = "Calibri"
            sheet.UsedRange.Font.Size = 11
            sheet.Rows(1).Font.Bold = True
            sheet.Rows(1).WrapText = True
            sheet.Rows(1).RowHeight = 32
            sheet.Activate()
            excel.ActiveWindow.SplitColumn = 0
            excel.ActiveWindow.SplitRow = 1
            excel.ActiveWindow.FreezePanes = True
        summary.Range("B7").Font.Size = 16
        sheets["Read me"].Activate()
        workbook.SaveAs(str(Path(__file__).with_name("inventory-planning.xlsx").resolve()), FileFormat=51)
    finally:
        try:
            if workbook is not None:
                workbook.Close(SaveChanges=False)
        finally:
            excel.Quit()


if __name__ == "__main__":
    main()
