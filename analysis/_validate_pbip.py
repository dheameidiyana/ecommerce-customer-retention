import json
import glob
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

tables = {}
for f in glob.glob("powerbi/EcommerceAnalytics.SemanticModel/definition/tables/*.tmdl"):
    name = os.path.basename(f)[:-5]
    cols, meas = [], []
    for line in open(f, encoding="utf-8"):
        s = line.strip()
        if s.startswith("column "):
            cols.append(s.split()[1])
        if s.startswith("measure "):
            meas.append(s.split("'")[1])
    tables[name] = {"cols": set(cols), "meas": set(meas)}

print({k: (len(v["cols"]), len(v["meas"])) for k, v in tables.items()})

errs = []
for f in glob.glob("powerbi/**/visual.json", recursive=True):
    j = json.load(open(f, encoding="utf-8"))
    qs = j.get("visual", {}).get("query", {}).get("queryState", {})
    for role, obj in qs.items():
        for p in obj.get("projections", []):
            fld = p.get("field", {})
            if "Column" in fld:
                e = fld["Column"]["Expression"]["SourceRef"]["Entity"]
                pr = fld["Column"]["Property"]
                if e not in tables or pr not in tables[e]["cols"]:
                    errs.append((f, role, e, pr))
            elif "Measure" in fld:
                e = fld["Measure"]["Expression"]["SourceRef"]["Entity"]
                pr = fld["Measure"]["Property"]
                if e not in tables or pr not in tables[e]["meas"]:
                    errs.append((f, role, e, pr))

print("bad refs:", len(errs))
for x in errs[:20]:
    print(x)

for t in tables:
    df = pd.read_csv(f"data/processed/{t}.csv", nrows=0)
    missing = set(df.columns) - tables[t]["cols"]
    extra = tables[t]["cols"] - set(df.columns)
    print(t, "csv cols", len(df.columns), "missing in model:", missing, "extra in model:", extra)

# page order vs folders
pj = json.load(open("powerbi/EcommerceAnalytics.Report/definition/pages/pages.json", encoding="utf-8"))
folders = set(os.listdir("powerbi/EcommerceAnalytics.Report/definition/pages"))
folders.discard("pages.json")
print("pageOrder ok:", set(pj["pageOrder"]) == folders, pj["pageOrder"])
