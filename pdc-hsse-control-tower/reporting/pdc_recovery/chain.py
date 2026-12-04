"""Record-level reconciliation across the recovery chain, one record = Consultant_ID x Contract_No x KPI_Code (week 39):

  S1 original consultant workbook (project input cell)        -> sources.read_workbook
  S2 recovered HTML dataset (data.json, week 39 slice)       -> sources.read_datajson
  S3 compatibility export (Data/source/Consultants/*/Data_Export.csv)
  S4 generated V3.0 workbook (Data_Export sheet, stored values)
  S5 consolidated Power BI export (build output Data/source/Consultants/*/Data_Export.csv)

plus the entity check: every S5 row's governed names equal the frozen projects_master / governed masters.
Every missing or unmatched record is listed (no sampling)."""
import csv
import glob
import os

import openpyxl

from . import sources as S


def _v(x):
    if x is None or (isinstance(x, str) and x.strip() == ""):
        return None
    try:
        return round(float(x), 9)
    except (TypeError, ValueError):
        return str(x).strip()


def _csv_rows(root):
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "source", "Consultants", "*", "Data_Export.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if str(r.get("Week_No")) == "39":
                out[(r["Consultant_ID"], r["Contract_No"], r["KPI_Code"])] = r
    return out


def _workbook_rows(folder):
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "CNS-*_W39.xlsx"))):
        ws = openpyxl.load_workbook(f, data_only=True, read_only=True)["Data_Export"]
        it = ws.iter_rows(values_only=True)
        hdr = list(next(it))
        for row in it:
            r = dict(zip(hdr, row))
            if r.get("Contract_No") in (None, ""):
                continue
            out[(str(r["Consultant_ID"]), str(r["Contract_No"]), str(r["KPI_Code"]))] = r | {"_file": os.path.basename(f)}
    return out


def run(W, D, compat_root, wb_folder, cons_root):
    s1 = {(i["Consultant_ID"], i["Contract_No"], i["KPI_Code"]): i for w in W for i in w["inputs"]}
    val = D["_value"]
    P, K, Wk = D["_dims"]
    s2 = {}
    for pi, p in enumerate(D["projects"]):
        for ki, k in enumerate(D["kpis"]):
            s2[(p["cns"], p["no"], k["code"])] = {"KPI_Value": val(pi, ki, Wk - 1), "Target": k["target"]}
    s3, s4, s5 = _csv_rows(compat_root), _workbook_rows(wb_folder), _csv_rows(cons_root)
    stages = {"S1 original workbook": s1, "S2 data.json W39": s2, "S3 compatibility export": s3,
              "S4 generated V3.0 workbook": s4, "S5 consolidated Power BI export": s5}
    keys = set().union(*[set(s) for s in stages.values()])
    missing, value_diff, target_diff = [], [], []
    for key in sorted(keys):
        present = {n: key in s for n, s in stages.items()}
        if not all(present.values()):
            missing.append({"key": "|".join(key), "absent_in": [n for n, ok in present.items() if not ok]})
            continue
        vals = {"S1": _v(s1[key]["Actual_Value"]), "S2": _v(s2[key]["KPI_Value"]), "S3": _v(s3[key]["KPI_Value"]),
                "S4": _v(s4[key].get("KPI_Value")), "S5": _v(s5[key]["KPI_Value"])}
        if len({repr(v) for v in vals.values()}) != 1:
            value_diff.append({"key": "|".join(key), **{k: v for k, v in vals.items()}})
        tg = {"S1": _v(s1[key]["Target"]), "S2": _v(s2[key]["Target"]), "S3": _v(s3[key]["Target"]),
              "S4": _v(s4[key].get("Target")), "S5": _v(s5[key]["Target"])}
        if len({repr(v) for v in tg.values()}) != 1:
            target_diff.append({"key": "|".join(key), **tg})
    counts = {n: len(s) for n, s in stages.items()}
    populated = {n: sum(1 for r in s.values() if _v(r.get("KPI_Value", r.get("Actual_Value"))) is not None) for n, s in stages.items()}
    # entity check on S5 vs the frozen master and the governed masters
    master = os.path.join(cons_root, "master")
    pm = {r["Contract_No"]: r for r in csv.DictReader(open(os.path.join(master, "projects_master.csv"), encoding="utf-8-sig"))}
    cm = {r["Consultant_ID"]: r for r in csv.DictReader(open(os.path.join(master, "consultants_master.csv"), encoding="utf-8-sig"))}
    km = {r["Contractor_ID"]: r for r in csv.DictReader(open(os.path.join(master, "contractors_master.csv"), encoding="utf-8-sig"))}
    ent = []
    for key, r in s5.items():
        p = pm.get(r["Contract_No"])
        checks = {"contract frozen": p is not None,
                  "consultant assignment = frozen": p is not None and r["Consultant_ID"] in p["Consultant_ID"].split(";"),
                  "consultant name governed": cm.get(r["Consultant_ID"], {}).get("Consultant_Name") == r["Consultant_Name"],
                  "contractor ID = frozen": p is not None and r.get("Contractor_ID") == p["Contractor_ID"],
                  "contractor name governed (fictional)": km.get(r.get("Contractor_ID"), {}).get("Contractor_Display_Name") == r["Contractor_Name"],
                  "project name governed": p is not None and p["Project_Name"] == r["Project_Name"]}
        bad = [c for c, ok in checks.items() if not ok]
        if bad:
            ent.append({"key": "|".join(key), "failed": bad})
    res = {"records_per_stage": counts, "populated_values_per_stage": populated, "keys_union": len(keys),
           "missing_or_unmatched": missing, "value_differences": value_diff, "target_differences": target_diff,
           "entity_failures": ent[:200], "entity_failure_count": len(ent)}
    res["result"] = "PASS" if not (missing or value_diff or target_diff or ent) else "FAIL"
    return res


def history_coverage(D, native_weeks=52, native_records=None):
    """Week-by-week coverage of the recovered HTML dataset vs the native Power BI baseline described by data.json meta."""
    val = D["_value"]
    P, K, Wk = D["_dims"]
    weeks = []
    for w in range(Wk):
        n = sum(1 for p in range(P) for k in range(K) if val(p, k, w) is not None)
        weeks.append({"Week_No": w + 1, "cells": P * K, "populated": n, "blank": P * K - n,
                      "provenance": "Recovered consultant workbooks (W39 package) - identical to data.json" if w + 1 == Wk else
                                    "data.json prototype trend value - generated by the HTML prototype (its own page: "
                                    "'earlier prototype weeks remain synthetic'); NOT the native Power BI history"})
    for w in range(Wk + 1, native_weeks + 1):
        weeks.append({"Week_No": w, "cells": P * K, "populated": 0, "blank": P * K,
                      "provenance": "NOT RECOVERED - present only in the native Power BI dataset"})
    return {"recovered_weeks": Wk, "native_weeks": native_weeks, "native_records": native_records or D["meta"].get("modelRecordsPBI"),
            "recovered_cells": P * K * Wk, "weeks": weeks}
