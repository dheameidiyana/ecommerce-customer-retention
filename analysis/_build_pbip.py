"""Generate a Power BI Project (PBIP) from the processed CSV star schema."""
from pathlib import Path
import json
import shutil
import uuid

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "powerbi"
DATA = ROOT / "data" / "processed"

NAME = "EcommerceAnalytics"
REPORT = OUT / f"{NAME}.Report"
MODEL = OUT / f"{NAME}.SemanticModel"
PBIP = OUT / f"{NAME}.pbip"

if OUT.exists():
    shutil.rmtree(OUT)
for p in [
    OUT,
    REPORT / "definition" / "pages",
    REPORT / "StaticResources" / "SharedResources" / "BaseThemes",
    MODEL / "definition" / "tables",
]:
    p.mkdir(parents=True, exist_ok=True)


def guid():
    return str(uuid.uuid4())


def w(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def wj(path: Path, obj):
    w(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


TABLES = {
    "fact_orders": {
        "columns": [
            ("order_id", "string", "none"),
            ("customer_id", "string", "none"),
            ("product_id", "string", "none"),
            ("order_date", "dateTime", "none"),
            ("quantity", "int64", "sum"),
            ("unit_price", "double", "sum"),
            ("revenue", "double", "sum"),
            ("order_status", "string", "none"),
            ("payment_method", "string", "none"),
            ("review_rating", "int64", "none"),
            ("order_year", "int64", "none"),
            ("order_month", "int64", "none"),
            ("order_day_of_week", "string", "none"),
        ],
        "measures": [
            ("Total Revenue", "SUM(fact_orders[revenue])", "#,##0"),
            ("Total Orders", "DISTINCTCOUNT(fact_orders[order_id])", "#,##0"),
            ("Total Customers", "DISTINCTCOUNT(fact_orders[customer_id])", "#,##0"),
            ("Avg Order Value", "DIVIDE([Total Revenue], [Total Orders])", "#,##0"),
            ("Total Quantity", "SUM(fact_orders[quantity])", "#,##0"),
            ("Churned Customers", "CALCULATE(COUNTROWS(dim_customer), dim_customer[churn] = 1)", "#,##0"),
            ("Active Customers", "CALCULATE(COUNTROWS(dim_customer), dim_customer[churn] = 0)", "#,##0"),
            ("Churn Rate", "DIVIDE([Churned Customers], COUNTROWS(dim_customer))", "0.0%"),
            ("Repeat Customers", "CALCULATE(COUNTROWS(dim_customer), dim_customer[frequency] > 1)", "#,##0"),
            ("Repeat Rate", "DIVIDE([Repeat Customers], COUNTROWS(dim_customer))", "0.0%"),
            ("Avg Historical CLV", "AVERAGE(dim_customer[monetary])", "#,##0"),
            ("Avg Predicted CLV", "AVERAGE(dim_customer[clv_predicted])", "#,##0"),
            ("Avg Recency Days", "AVERAGE(dim_customer[recency_days])", "#,##0"),
        ],
    },
    "dim_customer": {
        "columns": [
            ("customer_id", "string", "none"),
            ("gender", "string", "none"),
            ("age_group", "string", "none"),
            ("country", "string", "none"),
            ("first_order_date", "dateTime", "none"),
            ("last_order_date", "dateTime", "none"),
            ("recency_days", "int64", "none"),
            ("frequency", "int64", "none"),
            ("monetary", "double", "none"),
            ("avg_order_value", "double", "none"),
            ("total_quantity", "int64", "none"),
            ("tenure_days", "int64", "none"),
            ("r_score", "int64", "none"),
            ("f_score", "int64", "none"),
            ("m_score", "int64", "none"),
            ("rfm_score", "int64", "none"),
            ("rfm_segment", "string", "none"),
            ("churn", "int64", "none"),
            ("churn_probability", "double", "none"),
            ("clv_predicted", "double", "none"),
            ("clv_segment", "string", "none"),
            ("dominant_category", "string", "none"),
        ],
        "measures": [],
    },
    "dim_product": {
        "columns": [
            ("product_id", "string", "none"),
            ("product_name", "string", "none"),
            ("category", "string", "none"),
            ("unit_price", "double", "none"),
        ],
        "measures": [],
    },
    "dim_date": {
        "columns": [
            ("date", "dateTime", "none"),
            ("year", "int64", "none"),
            ("quarter", "string", "none"),
            ("month", "int64", "none"),
            ("month_name", "string", "none"),
            ("year_month", "string", "none"),
            ("day", "int64", "none"),
            ("day_name", "string", "none"),
            ("day_of_week", "int64", "none"),
        ],
        "measures": [],
    },
}

M_TYPE = {
    "string": "type text",
    "int64": "Int64.Type",
    "double": "type number",
    "dateTime": "type date",
}


def tmdl_table(name, spec):
    lines = [f"table {name}", f"\tlineageTag: {guid()}", ""]
    for col, dtype, summ in spec["columns"]:
        lines += [
            f"\tcolumn {col}",
            f"\t\tdataType: {dtype}",
            f"\t\tsummarizeBy: {summ}",
            f"\t\tsourceColumn: {col}",
            "",
        ]
    for mname, expr, fmt in spec["measures"]:
        lines += [f"\tmeasure '{mname}' = {expr}", f"\t\tformatString: {fmt}", ""]
    types = ", ".join(f'{{"{c}", {M_TYPE[d]}}}' for c, d, _ in spec["columns"])
    m = (
        "\tpartition " + name + " = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        "\t\t\t\tlet\n"
        f'\t\t\t\t\tSource = Csv.Document(File.Contents(CsvFolder & "\\{name}.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        '\t\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n'
        f'\t\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{{types}}})\n'
        "\t\t\t\tin\n"
        '\t\t\t\t\t#"Changed Type"\n'
    )
    return "\n".join(lines) + "\n" + m


w(MODEL / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
w(
    MODEL / "definition" / "expressions.tmdl",
    'expression CsvFolder = "' + str(DATA) + '" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n',
)
w(
    MODEL / "definition" / "model.tmdl",
    "model Model\n"
    "\tculture: en-US\n"
    "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
    "\tsourceQueryCulture: en-US\n"
    "\tdataAccessOptions\n"
    "\t\tlegacyRedirects\n"
    "\t\treturnErrorValuesAsNull\n"
    "\n"
    "annotation __PBI_TimeIntelligenceEnabled = 0\n"
    "\n"
    'annotation PBI_QueryOrder = ["fact_orders","dim_customer","dim_product","dim_date"]\n'
    "\n"
    "ref table fact_orders\n"
    "ref table dim_customer\n"
    "ref table dim_product\n"
    "ref table dim_date\n"
    "\n"
    "ref cultureInfo en-US\n",
)

for tname, spec in TABLES.items():
    w(MODEL / "definition" / "tables" / f"{tname}.tmdl", tmdl_table(tname, spec))

rels = [
    ("fact_orders", "customer_id", "dim_customer", "customer_id"),
    ("fact_orders", "product_id", "dim_product", "product_id"),
    ("fact_orders", "order_date", "dim_date", "date"),
]
rel_txt = "\n\n".join(
    f"relationship {guid()}\n\tfromColumn: {ft}.{fc}\n\ttoColumn: {tt}.{tc}"
    for ft, fc, tt, tc in rels
)
w(MODEL / "definition" / "relationships.tmdl", rel_txt + "\n")

wj(MODEL / "definition.pbism", {"version": "4.2", "settings": {}})
wj(
    MODEL / ".platform",
    {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": guid()},
    },
)
wj(MODEL / "diagramLayout.json", {"version": "1.0", "diagrams": [{"name": "Layout", "nodes": [], "edges": []}]})

wj(PBIP, {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
wj(
    REPORT / ".platform",
    {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": guid()},
    },
)
wj(REPORT / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
wj(
    REPORT / "definition" / "version.json",
    {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    },
)
wj(
    REPORT / "definition" / "report.json",
    {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {
                "name": "CY24SU10",
                "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
                "type": "SharedResources",
            }
        },
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}],
            }
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    },
)


def col(entity, prop):
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def meas(entity, prop):
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def visual(name, vtype, x, y, wdt, hgt, qstate, title=None):
    v = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.3.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 1000, "height": hgt, "width": wdt, "tabOrder": 1000},
        "visual": {"visualType": vtype, "query": {"queryState": qstate}, "drillFilterOtherVisuals": True},
    }
    if title:
        v["visual"]["visualContainerObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    }
                }
            ]
        }
    return v


def card(name, entity, prop, x, y, wdt=300, hgt=90):
    return visual(name, "cardVisual", x, y, wdt, hgt, {"Data": {"projections": [meas(entity, prop)]}})


def bar(name, entity, dim, measure, x, y, wdt=400, hgt=240, title=None, vtype="barChart"):
    return visual(
        name, vtype, x, y, wdt, hgt,
        {"Category": {"projections": [col(entity, dim)]}, "Y": {"projections": [meas("fact_orders", measure)]}},
        title,
    )


def line(name, entity, dim, measure, x, y, wdt=600, hgt=240, title=None):
    return visual(
        name, "lineChart", x, y, wdt, hgt,
        {"Category": {"projections": [col(entity, dim)]}, "Y": {"projections": [meas("fact_orders", measure)]}},
        title,
    )


def table(name, fields, x, y, wdt=500, hgt=240, title=None):
    return visual(name, "tableEx", x, y, wdt, hgt, {"Values": {"projections": fields}}, title)


def slicer(name, entity, dim, x, y, wdt=200, hgt=90, title=None):
    v = visual(name, "slicer", x, y, wdt, hgt, {"Values": {"projections": [col(entity, dim)]}}, title)
    v["visual"]["objects"] = {"data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]}
    return v


pages = []


def add_page(pid, display, visuals, w=1280, h=720):
    pages.append({"id": pid, "display": display, "visuals": visuals, "w": w, "h": h})


add_page("executive_overview", "Executive Overview", [
    card("v1", "fact_orders", "Total Revenue", 8, 8),
    card("v2", "fact_orders", "Total Orders", 320, 8),
    card("v3", "fact_orders", "Total Customers", 632, 8),
    card("v4", "fact_orders", "Avg Order Value", 944, 8),
    line("v5", "dim_date", "year_month", "Total Revenue", 8, 110, 860, 270, "Revenue per Bulan"),
    slicer("v6", "dim_date", "year", 880, 110, 180, 90, "Tahun"),
    bar("v7", "dim_product", "category", "Total Revenue", 880, 210, 390, 250, "Revenue per Kategori"),
    bar("v8", "dim_customer", "country", "Total Revenue", 8, 390, 620, 320, "Revenue per Negara"),
    bar("v9", "dim_customer", "rfm_segment", "Total Revenue", 640, 390, 630, 320, "Revenue per Segmen RFM"),
])

add_page("rfm_analysis", "RFM", [
    card("v1", "fact_orders", "Total Customers", 8, 8),
    card("v2", "fact_orders", "Repeat Customers", 320, 8),
    card("v3", "fact_orders", "Repeat Rate", 632, 8),
    card("v4", "fact_orders", "Avg Recency Days", 944, 8),
    bar("v5", "dim_customer", "rfm_segment", "Total Customers", 8, 110, 620, 270, "Jumlah Customer per Segmen"),
    slicer("v6", "dim_customer", "rfm_segment", 640, 110, 200, 90, "Segmen"),
    bar("v7", "dim_customer", "rfm_segment", "Total Revenue", 640, 210, 630, 170, "Revenue per Segmen"),
    table("v8", [
        col("dim_customer", "rfm_segment"),
        meas("fact_orders", "Total Customers"),
        meas("fact_orders", "Total Revenue"),
        meas("fact_orders", "Avg Recency Days"),
        meas("fact_orders", "Repeat Rate"),
    ], 8, 390, 1260, 320, "Ringkasan RFM"),
])

add_page("churn_analysis", "Churn", [
    card("v1", "fact_orders", "Churned Customers", 8, 8),
    card("v2", "fact_orders", "Active Customers", 320, 8),
    card("v3", "fact_orders", "Churn Rate", 632, 8),
    card("v4", "fact_orders", "Avg Recency Days", 944, 8),
    bar("v5", "dim_customer", "rfm_segment", "Churn Rate", 8, 110, 620, 270, "Churn Rate per Segmen"),
    slicer("v6", "dim_customer", "country", 640, 110, 200, 90, "Negara"),
    bar("v7", "dim_customer", "country", "Churned Customers", 640, 210, 630, 170, "Churned Customers per Negara"),
    table("v8", [
        col("dim_customer", "customer_id"),
        col("dim_customer", "rfm_segment"),
        col("dim_customer", "recency_days"),
        col("dim_customer", "churn_probability"),
        meas("fact_orders", "Avg Historical CLV"),
    ], 8, 390, 1260, 320, "Customer Berisiko"),
])

add_page("clv_analysis", "CLV", [
    card("v1", "fact_orders", "Avg Historical CLV", 8, 8),
    card("v2", "fact_orders", "Avg Predicted CLV", 320, 8),
    card("v3", "fact_orders", "Total Revenue", 632, 8),
    card("v4", "fact_orders", "Avg Order Value", 944, 8),
    bar("v5", "dim_customer", "rfm_segment", "Avg Historical CLV", 8, 110, 620, 270, "Avg CLV Historis per Segmen"),
    slicer("v6", "dim_customer", "clv_segment", 640, 110, 200, 90, "Segmen CLV"),
    bar("v7", "dim_customer", "clv_segment", "Total Customers", 640, 210, 630, 170, "Customer per Segmen CLV"),
    table("v8", [
        col("dim_customer", "customer_id"),
        col("dim_customer", "rfm_segment"),
        col("dim_customer", "monetary"),
        col("dim_customer", "clv_predicted"),
        col("dim_customer", "churn_probability"),
    ], 8, 390, 1260, 320, "Top Customer by CLV"),
])

add_page("customer_detail", "Customer Detail", [
    card("v1", "fact_orders", "Total Customers", 8, 8),
    card("v2", "fact_orders", "Total Revenue", 320, 8),
    card("v3", "fact_orders", "Churn Rate", 632, 8),
    card("v4", "fact_orders", "Avg Historical CLV", 944, 8),
    slicer("v5", "dim_customer", "country", 8, 110, 200, 90, "Negara"),
    slicer("v6", "dim_customer", "rfm_segment", 220, 110, 200, 90, "Segmen"),
    table("v7", [
        col("dim_customer", "customer_id"),
        col("dim_customer", "gender"),
        col("dim_customer", "age_group"),
        col("dim_customer", "country"),
        col("dim_customer", "rfm_segment"),
        col("dim_customer", "frequency"),
        col("dim_customer", "monetary"),
        col("dim_customer", "recency_days"),
        col("dim_customer", "churn"),
        col("dim_customer", "churn_probability"),
        col("dim_customer", "clv_predicted"),
    ], 8, 210, 1260, 500, "Detail Customer"),
])

page_ids = [p["id"] for p in pages]
wj(
    REPORT / "definition" / "pages" / "pages.json",
    {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": page_ids,
        "activePageName": page_ids[0],
    },
)

for p in pages:
    pdir = REPORT / "definition" / "pages" / p["id"]
    wj(
        pdir / "page.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": p["id"],
            "displayName": p["display"],
            "displayOption": "FitToPage",
            "height": p["h"],
            "width": p["w"],
        },
    )
    for v in p["visuals"]:
        wj(pdir / "visuals" / v["name"] / "visual.json", v)

print("PBIP generated at:", OUT)
print("Pages:", page_ids)
print("Visuals per page:", [len(p["visuals"]) for p in pages])
