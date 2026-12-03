import hashlib
from pathlib import Path
from urllib.request import urlopen


COMMIT = "1346b94fab23bfa7edfdb32afae52282ddc3bfaa"
BASE_URL = (
    f"https://raw.githubusercontent.com/microsoft/sql-server-samples/{COMMIT}"
    "/samples/databases/adventure-works/oltp-install-script"
)
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
FILES = {
    "SalesOrderHeader": (
        "cf637c7d58006ebbc13daf0b8ed6cf7f738165d298ae0b5479a59237429c1882",
        "SalesOrderID RevisionNumber OrderDate DueDate ShipDate Status OnlineOrderFlag "
        "SalesOrderNumber PurchaseOrderNumber AccountNumber CustomerID SalesPersonID "
        "TerritoryID BillToAddressID ShipToAddressID ShipMethodID CreditCardID "
        "CreditCardApprovalCode CurrencyRateID SubTotal TaxAmt Freight TotalDue Comment "
        "rowguid ModifiedDate".split(),
    ),
    "SalesOrderDetail": (
        "220129977aa63e34fa4a1d66c2604bd2184373151efb09c98b343371ba77ab8a",
        "SalesOrderID SalesOrderDetailID CarrierTrackingNumber OrderQty ProductID "
        "SpecialOfferID UnitPrice UnitPriceDiscount LineTotal rowguid ModifiedDate".split(),
    ),
    "PurchaseOrderHeader": (
        "fd3b6d356238c5adc938e427fd5c523ee9e405fba1343852dfba85a0a888113c",
        "PurchaseOrderID RevisionNumber Status EmployeeID VendorID ShipMethodID OrderDate "
        "ShipDate SubTotal TaxAmt Freight TotalDue ModifiedDate".split(),
    ),
    "PurchaseOrderDetail": (
        "4e2e27e7a165bf1aa7e7675a7eebcb25c22a1c7bd0e2e3d7ce0f8ff53060c2d9",
        "PurchaseOrderID PurchaseOrderDetailID DueDate OrderQty ProductID UnitPrice "
        "LineTotal ReceivedQty RejectedQty StockedQty ModifiedDate".split(),
    ),
    "WorkOrder": (
        "e6618bf291defe9fa645d795b1a951ecdfc04bc88746b12b196337485b2289b1",
        "WorkOrderID ProductID OrderQty StockedQty ScrappedQty StartDate EndDate DueDate "
        "ScrapReasonID ModifiedDate".split(),
    ),
    "WorkOrderRouting": (
        "1e15eed408d37ca355167e505b4b1e65cfabf4909f92abe54839b158453f9000",
        "WorkOrderID ProductID OperationSequence LocationID ScheduledStartDate "
        "ScheduledEndDate ActualStartDate ActualEndDate ActualResourceHrs PlannedCost "
        "ActualCost ModifiedDate".split(),
    ),
    "TransactionHistory": (
        "af17e234f9640d3b1d76e3ad46a09df2bb14eae865fea0aca7fae0822f9cd91a",
        "TransactionID ProductID ReferenceOrderID ReferenceOrderLineID TransactionDate "
        "TransactionType Quantity ActualCost ModifiedDate".split(),
    ),
    "Product": (
        "df0379a7cba8b11b97ea5d104cf1313ef9f683137b6426f2fac6bb8c74c2a2ea",
        "ProductID Name ProductNumber MakeFlag FinishedGoodsFlag Color SafetyStockLevel "
        "ReorderPoint StandardCost ListPrice Size SizeUnitMeasureCode WeightUnitMeasureCode "
        "Weight DaysToManufacture ProductLine Class Style ProductSubcategoryID ProductModelID "
        "SellStartDate SellEndDate DiscontinuedDate rowguid ModifiedDate".split(),
    ),
    "ProductVendor": (
        "d66c695e30deeb206f3b329a922fea905b42078ef9cbf546c421b49789bcc6fe",
        "ProductID BusinessEntityID AverageLeadTime StandardPrice LastReceiptCost "
        "LastReceiptDate MinOrderQty MaxOrderQty OnOrderQty UnitMeasureCode ModifiedDate".split(),
    ),
    "ProductSubcategory": (
        "a90dce80f310044b99a920790cbf60b83982079af421a5935fda7bc7ab69bc75",
        "ProductSubcategoryID ProductCategoryID Name rowguid ModifiedDate".split(),
    ),
    "ProductCategory": (
        "d86dde135e023960633ed1d6a2fb72f56b74aa2f7d07af983b6bff5e33dfceb2",
        "ProductCategoryID Name rowguid ModifiedDate".split(),
    ),
    "Customer": (
        "4704aa5b46aed326599014524c821aca50e938587e6a1133c0f6d9aae5c5efc6",
        "CustomerID PersonID StoreID TerritoryID AccountNumber rowguid ModifiedDate".split(),
    ),
    "SalesTerritory": (
        "cb087c101765605e848635f6127123b1a0814397635ce5faebe52f516ccfc861",
        "TerritoryID Name CountryRegionCode Group SalesYTD SalesLastYear CostYTD "
        "CostLastYear rowguid ModifiedDate".split(),
    ),
    "Vendor": (
        "075c70b53fc860bf4a562b56df027b961ac4051f0fd0b75faaa106b5dae110e3",
        "BusinessEntityID AccountNumber Name CreditRating PreferredVendorStatus "
        "ActiveFlag PurchasingWebServiceURL ModifiedDate".split(),
    ),
    "Location": (
        "7bb94b3313fa91dcf451b5a4f43f31bc2b5061a1c9370849a0ba1234ba5a0d47",
        "LocationID Name CostRate Availability ModifiedDate".split(),
    ),
    "ScrapReason": (
        "cc0cab5472e4f94922500329286677c6209fe77114e1d6edcf713d1cf5919e8f",
        "ScrapReasonID Name ModifiedDate".split(),
    ),
    "ShipMethod": (
        "e366e56c63165a300a314fcba1237f54f2d0b94b4a3eb88bd15fb0437c2a37cb",
        "ShipMethodID Name ShipBase ShipRate rowguid ModifiedDate".split(),
    ),
    "ProductInventory": (
        "0eb400b3a9f0abea533ca91746950ac18ec01788ace01fd1b5cfa729904c2e86",
        "ProductID LocationID Shelf Bin Quantity rowguid ModifiedDate".split(),
    ),
}


def verify_checksum(path: Path, expected: str) -> None:
    with path.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: expected {expected}, got {actual}")


def download_file(name: str, directory: Path = RAW_DIR) -> Path:
    expected, _ = FILES[name]
    path = directory / f"{name}.csv"
    if not path.exists():
        directory.mkdir(parents=True, exist_ok=True)
        with urlopen(f"{BASE_URL}/{name}.csv", timeout=60) as response:
            path.write_bytes(response.read())
    verify_checksum(path, expected)
    return path


def read_rows(path: Path, column_count: int) -> list[tuple[str | None, ...]]:
    rows = []
    with path.open(encoding="utf-8", newline="\n") as source:
        for line_number, line in enumerate(source, start=1):
            fields = line.removesuffix("\n").split("\t")
            if len(fields) != column_count:
                raise ValueError(
                    f"{path}:{line_number}: expected {column_count} fields, got {len(fields)}"
                )
            rows.append(tuple(field if field != "" else None for field in fields))
    return rows
