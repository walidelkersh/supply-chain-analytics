from datetime import date
from pathlib import Path

import win32com.client


MONTHLY_REVENUE_QUERY = r'''let
    // Change these two values for another SQL Server or database.
    Server = "localhost\SQLEXPRESS",
    Database = "supply_chain",
    Source = Sql.Database(Server, Database),
    Sales = Source{[Schema="gold", Item="fact_sales"]}[Data],
    Dates = Source{[Schema="gold", Item="dim_date"]}[Data],
    SalesColumns = Table.SelectColumns(Sales, {"order_date_key", "line_amount"}),
    DateColumns = Table.SelectColumns(Dates, {"date_key", "month_start"}),
    Joined = Table.NestedJoin(SalesColumns, {"order_date_key"}, DateColumns, {"date_key"}, "OrderDate", JoinKind.Inner),
    Months = Table.ExpandTableColumn(Joined, "OrderDate", {"month_start"}, {"month_start"}),
    ComparableMonths = Table.SelectRows(Months, each [month_start] >= #date(2022, 6, 1) and [month_start] <= #date(2025, 4, 1)),
    MonthlyRevenue = Table.Group(ComparableMonths, {"month_start"}, {{"revenue", each List.Sum([line_amount]), type number}}),
    Sorted = Table.Sort(MonthlyRevenue, {{"month_start", Order.Ascending}})
in
    Sorted'''

FORECAST_COLUMNS = (
    ("Month", "mmm yyyy", 16),
    ("Actual", "$#,##0.00", 22),
    ("Set", None, 16),
    ("Forecast", "$#,##0.00", 22),
    ("Lower", "$#,##0.00", 22),
    ("Upper", "$#,##0.00", 22),
    ("Seasonal naive", "$#,##0.00", 22),
    ("Absolute % error (forecast)", "0.00%", 27),
    ("Absolute % error (naive)", "0.00%", 27),
)


def load_query(workbook, sheet, name, formula):
    workbook.Queries.Add(name, formula)
    source = (
        "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;"
        f'Location={name};Extended Properties=""'
    )
    # Excel accepts a Mashup QueryTable here but refuses a direct Mashup ListObject.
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


def excel_date(year, month):
    # pywin32 sends a datetime with the local time zone, which lands at 10:00 and breaks exact lookups.
    return (date(year, month, 1) - date(1899, 12, 30)).days


def main():
    excel = win32com.client.DispatchEx("Excel.Application")
    workbook = None
    try:
        excel.Visible = False
        excel.DisplayAlerts = False
        workbook = excel.Workbooks.Add(-4167)
        sheets = {}
        for position, name in enumerate((
            "Read me", "Inputs", "Summary", "Forecast", "Monthly revenue", "Checks",
        )):
            sheet = workbook.Worksheets(1) if position == 0 else workbook.Worksheets.Add()
            sheet.Name = name
            sheets[name] = sheet
        for name in reversed(tuple(sheets)):
            # Worksheets.Add ignores After through COM, so order the finished sheets explicitly.
            sheets[name].Move(workbook.Worksheets(1))
        excel.Calculation = -4135

        read_me = sheets["Read me"]
        explanations = (
            "Demand forecast: test a monthly revenue forecast against a seasonal naive baseline.",
            "Data comes from SQL Server through Power Query. Refresh with Data > Refresh All.",
            "MonthlyRevenue joins gold.fact_sales to gold.dim_date on order_date_key = date_key and sums line_amount by month_start.",
            "Change Server and Database at the top of the MonthlyRevenue query for another SQL Server.",
            "The comparable history is June 2022 to April 2025: 35 complete months.",
            "Sales started on 30 May 2022, so May 2022 has only two days and is excluded.",
            "Store orders end after April 2025 and bike orders after May 2025; May and June 2025 are not comparable.",
            "FORECAST.ETS uses Excel's AAA exponential smoothing, with seasonality 12 for a yearly pattern in monthly revenue.",
            "The default training set is June 2022 to December 2024 (31 months); January to April 2025 is the four-month holdout.",
            "Only months before Holdout start train the model; holdout actuals never enter ETS or its confidence calculation.",
            "Lower and Upper are forecast minus/plus the 95% interval radius from FORECAST.ETS.CONFINT.",
            "The seasonal naive forecast is the actual revenue of the same month one year earlier.",
            "MAPE is the mean absolute percentage error on the holdout. Lower MAPE wins the comparison.",
            "Bias = SUM(forecast - actual) / SUM(actual) on the holdout; positive bias means overforecasting.",
            "Edit the shaded Inputs cells. Months after Holdout end are unused if the holdout is shortened.",
            "Limits: four holdout months is a small test; this forecasts revenue, not units or true consumption.",
            "Requires desktop Excel with Power Query, XLOOKUP, FILTER, FORECAST.ETS and FORECAST.ETS.CONFINT.",
        )
        read_me.Range(f"A1:A{len(explanations)}").Value = tuple((text,) for text in explanations)
        read_me.Columns("A").ColumnWidth = 115
        read_me.UsedRange.WrapText = True
        read_me.UsedRange.Rows.AutoFit()

        inputs = sheets["Inputs"]
        inputs.Range("A1:B1").Value = (("Input", "Value"),)
        for row, (label, name, value, number_format, validation) in enumerate((
            ("Holdout start", "HoldoutStart", excel_date(2025, 1), "mmm yyyy",
             "=AND(ISNUMBER(B2),DAY(B2)=1,B2=INT(B2),B2>=DATE(2024,6,1),B2<=B3)"),
            ("Holdout end", "HoldoutEnd", excel_date(2025, 4), "mmm yyyy",
             "=AND(ISNUMBER(B3),DAY(B3)=1,B3=INT(B3),B3>=B2,B3<=DATE(2025,4,1))"),
            ("Seasonality", "Seasonality", 12, "0",
             "=AND(ISNUMBER(B4),B4=INT(B4),B4>=2,B4<=8760)"),
            ("Confidence", "Confidence", 0.95, "0%",
             "=AND(ISNUMBER(B5),B5>0,B5<1)"),
        ), start=2):
            inputs.Cells(row, 1).Value = label
            cell = inputs.Cells(row, 2)
            cell.Value = value
            cell.NumberFormat = number_format
            cell.Interior.Color = 0xE6F0FA
            workbook.Names.Add(name, f"='Inputs'!$B${row}")
            cell.Validation.Add(7, 1, 1, validation)
            cell.Validation.ShowError = True
        inputs.Columns("A").ColumnWidth = 30
        inputs.Columns("B").ColumnWidth = 18

        history = load_query(workbook, sheets["Monthly revenue"], "MonthlyRevenue", MONTHLY_REVENUE_QUERY)
        excel.CalculateUntilAsyncQueriesDone()
        for column, number_format, width in zip(history.ListColumns, ("mmm yyyy", "$#,##0.00"), (16, 22)):
            column.DataBodyRange.NumberFormat = number_format
            column.Range.ColumnWidth = width

        forecast_sheet = sheets["Forecast"]
        months = tuple(
            (excel_date(year, month),)
            for year in range(2022, 2026)
            for month in range(1, 13)
            if (2022, 6) <= (year, month) <= (2025, 4)
        )
        last_row = len(months) + 1
        forecast_sheet.Range("A1:I1").Value = (tuple(column[0] for column in FORECAST_COLUMNS),)
        forecast = forecast_sheet.ListObjects.Add(1, forecast_sheet.Range(f"A1:I{last_row}"), None, 1)
        forecast.Name = "Forecast"
        forecast.TableStyle = "TableStyleMedium2"
        forecast.ListColumns("Month").DataBodyRange.Value = months
        training_values = 'FILTER(Forecast[Actual],Forecast[Month]<HoldoutStart)'
        training_months = 'FILTER(Forecast[Month],Forecast[Month]<HoldoutStart)'
        interval = f"FORECAST.ETS.CONFINT([@Month],{training_values},{training_months},Confidence,Seasonality)"
        formulas = {
            "Actual": "=XLOOKUP([@Month],MonthlyRevenue[month_start],MonthlyRevenue[revenue])",
            "Set": '=IF([@Month]<HoldoutStart,"Training",IF([@Month]<=HoldoutEnd,"Holdout",""))',
            "Forecast": f'=IF([@Set]="Holdout",FORECAST.ETS([@Month],{training_values},{training_months},Seasonality),"")',
            "Lower": f'=IF([@Set]="Holdout",[@Forecast]-{interval},"")',
            "Upper": f'=IF([@Set]="Holdout",[@Forecast]+{interval},"")',
            "Seasonal naive": '=IF([@Set]="Holdout",XLOOKUP(EDATE([@Month],-12),Forecast[Month],Forecast[Actual]),"")',
            "Absolute % error (forecast)": '=IF([@Set]="Holdout",ABS(([@Forecast]-[@Actual])/[@Actual]),"")',
            "Absolute % error (naive)": '=IF([@Set]="Holdout",ABS(([@[Seasonal naive]]-[@Actual])/[@Actual]),"")',
        }
        for name, formula in formulas.items():
            forecast.ListColumns(name).DataBodyRange.Formula2 = formula
        for name, number_format, width in FORECAST_COLUMNS:
            column = forecast.ListColumns(name)
            if number_format:
                column.DataBodyRange.NumberFormat = number_format
            column.Range.ColumnWidth = width

        summary = sheets["Summary"]
        summary.Range("A1:B1").Value = (("Holdout accuracy", "Value"),)
        for row, (label, formula) in enumerate((
            ("ETS MAPE", '=AVERAGEIFS(Forecast[Absolute % error (forecast)],Forecast[Set],"Holdout")'),
            ("Seasonal naive MAPE", '=AVERAGEIFS(Forecast[Absolute % error (naive)],Forecast[Set],"Holdout")'),
            ("ETS bias", '=SUM(FILTER(Forecast[Forecast],Forecast[Set]="Holdout")-FILTER(Forecast[Actual],Forecast[Set]="Holdout"))/SUM(FILTER(Forecast[Actual],Forecast[Set]="Holdout"))'),
        ), start=2):
            summary.Cells(row, 1).Value = label
            summary.Cells(row, 2).Formula2 = formula
        summary.Range("B2:B4").NumberFormat = "0.00%"
        summary.Range("A6").Value = "Verdict"
        summary.Range("B6").Formula2 = '=IF(B2<B3,"ETS beats the seasonal naive forecast","ETS does not beat the seasonal naive forecast")'
        summary.Columns("A").ColumnWidth = 30
        summary.Columns("B").ColumnWidth = 60

        # Formula-empty strings can plot as zero; hidden chart ranges use NA() for training months.
        for position, name in enumerate(("Forecast", "Lower", "Upper"), start=5):
            summary.Cells(1, position).Value = name
            summary.Cells(2, position).Formula2 = f'=IF(Forecast[Set]="Holdout",Forecast[{name}],NA())'
        summary.Columns("E:G").Hidden = True
        chart = summary.ChartObjects().Add(15, 155, 850, 380).Chart
        chart.ChartType = 4
        while chart.SeriesCollection().Count:
            chart.SeriesCollection(1).Delete()
        for position, (name, values) in enumerate((
            ("Actual", forecast.ListColumns("Actual").DataBodyRange),
            ("Forecast", summary.Range(f"E2:E{last_row}")),
            ("Lower", summary.Range(f"F2:F{last_row}")),
            ("Upper", summary.Range(f"G2:G{last_row}")),
        ), start=1):
            series = chart.SeriesCollection().NewSeries()
            series.Name = name
            series.XValues = forecast.ListColumns("Month").DataBodyRange
            series.Values = values
            series.Format.Line.Weight = 0.75 if position >= 3 else 1.75
            if position >= 3:
                series.Format.Line.ForeColor.RGB = 0x999999
                series.Format.Line.DashStyle = 4  # msoLineDash: the interval bounds should recede.
        chart.PlotVisibleOnly = False
        chart.DisplayBlanksAs = 1
        chart.HasTitle = True
        chart.ChartTitle.Text = "Monthly revenue: actual and forecast"
        chart.HasLegend = True
        chart.Axes(1).TickLabels.NumberFormat = "mmm yy"
        chart.Axes(2).TickLabels.NumberFormat = '$#,##0.0,,"M"'

        checks = sheets["Checks"]
        checks.Range("A1:B1").Value = (("Check", "Pass"),)
        for row, (label, formula) in enumerate((
            ("35 history rows", "=ROWS(MonthlyRevenue[#Data])=35"),
            ("4 holdout rows", '=COUNTIF(Forecast[Set],"Holdout")=4'),
            ("No blank forecast in holdout rows", '=COUNT(FILTER(Forecast[Forecast],Forecast[Set]="Holdout"))=COUNTIF(Forecast[Set],"Holdout")'),
            ("Lower <= Forecast <= Upper on every holdout row", '=AND(ISNUMBER(FILTER(Forecast[Lower],Forecast[Set]="Holdout")),ISNUMBER(FILTER(Forecast[Upper],Forecast[Set]="Holdout")),FILTER(Forecast[Lower],Forecast[Set]="Holdout")<=FILTER(Forecast[Forecast],Forecast[Set]="Holdout"),FILTER(Forecast[Forecast],Forecast[Set]="Holdout")<=FILTER(Forecast[Upper],Forecast[Set]="Holdout"))'),
            ("Training has at least 24 months and two seasonal cycles", '=COUNTIF(Forecast[Set],"Training")>=MAX(24,2*Seasonality)'),
            ("Every actual is numeric and positive for percentage errors", "=AND(COUNT(Forecast[Actual])=35,MIN(Forecast[Actual])>0)"),
        ), start=2):
            checks.Cells(row, 1).Value = label
            checks.Cells(row, 2).Formula2 = formula
        checks.Range("A8").Value = "All checks pass"
        checks.Range("B8").Formula2 = "=AND(B2:B7)"
        checks.Columns("A").ColumnWidth = 65
        checks.Columns("B").ColumnWidth = 18

        excel.Calculation = -4105
        excel.CalculateFullRebuild()
        if checks.Range("B8").Value is not True:
            failed = [checks.Cells(row, 1).Value for row in range(2, 8) if checks.Cells(row, 2).Value is not True]
            raise ValueError(f"Demand forecast workbook checks failed: {failed}")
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
        sheets["Read me"].Activate()
        workbook.SaveAs(str(Path(__file__).with_name("demand-forecast.xlsx").resolve()), 51)
    finally:
        try:
            if workbook is not None:
                workbook.Close(False)
        finally:
            excel.Quit()


if __name__ == "__main__":
    main()
