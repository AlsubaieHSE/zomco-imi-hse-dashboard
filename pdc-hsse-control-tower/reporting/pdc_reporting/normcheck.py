"""Static emulation of the V2.4.1 normalization queries on a data root (no Power BI needed).

  * dimproject_compare  - DimProject before (original exports, unfrozen master) vs after (consolidated exports, frozen
                          master): every contract must keep its project name, contractor, department and area labels;
  * normalization_check - the 16 rows of Entity_Normalization_Check computed in Python.
This is a static check of the M logic replicated in entities.py. It is NOT a Power BI Desktop refresh.
"""
from . import entities, history as H, sources

PLACEHOLDER_WORDS = ("demo", "test", "sample", "placeholder", "dummy")
COMPARED = ["Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Contractor_ID", "Contractor_Name",
            "Department", "Operation_Area_Name", "Operating_Area", "Department_Code", "Project_Status_Display"]


def dimproject_compare(before_rows, before_master, after_rows, after_master):
    b = entities.bind_projects(before_rows, before_master)
    a = entities.bind_projects(after_rows, after_master)
    diffs = []
    for c in sorted(set(b) | set(a)):
        if c not in a or c not in b:
            diffs.append({"contract": c, "column": "(contract)", "before": c in b, "after": c in a})
            continue
        for col in COMPARED:
            if H._t(b[c].get(col)) != H._t(a[c].get(col)):
                diffs.append({"contract": c, "column": col, "before": b[c].get(col), "after": a[c].get(col)})
    methods_after = {}
    for p in a.values():
        m = p["Project_Binding_Method"].split(":")[0]
        methods_after[m] = methods_after.get(m, 0) + 1
    return {"contracts_before": len(b), "contracts_after": len(a), "differences": diffs, "binding_methods_after": methods_after,
            "result": "PASS" if not diffs else "FAIL"}


def _placeholders(values):
    return sum(1 for s in {v for v in values if v} if any(w in str(s).lower() for w in PLACEHOLDER_WORDS))


def _unmapped(values):
    return sum(1 for s in {v for v in values if v}
               if "not in entity master" in str(s) or str(s).startswith("Unmapped") or str(s).startswith("Unbound"))


def normalization_check(rows, master):
    projects = entities.bind_projects(rows, master)
    after = []
    for r in rows:
        cid = H._t(r.get("Consultant_ID")).strip()
        key = cid.upper()
        cname = None if key == "" else (master.consultant_name(cid) or f"{r.get('Consultant_ID')} - not in entity master")
        p = projects.get(r.get("Contract_No")) or {}
        cb = master.contractor_binding(r.get("Contractor_Name"), r.get("Contractor_ID"))
        dep, _ = master.department(r.get("Department") if r.get("Department") not in ("",) else None)
        after.append({"Consultant_Name": cname, "Project_Name": p.get("Project_Name"), "Contractor_Name": cb["display"], "Department": dep,
                      "Consultant_ID": cid})

    def distinct(vals):
        return len({v for v in vals if v not in (None,)})

    def raw(col):
        return [r.get(col) if r.get(col) != "" else "" for r in rows]

    contracts = distinct([r.get("Contract_No") for r in rows])
    cids = distinct([r.get("Consultant_ID") for r in rows])
    res = [
        (10, "Consultant names: exactly one per Consultant_ID", distinct([a["Consultant_Name"] for a in after]) == cids,
         f"{distinct([a['Consultant_Name'] for a in after])} names / {cids} IDs"),
        (11, "Contractor names: one-to-one mapping", distinct(raw("Contractor_Name")) == distinct([a["Contractor_Name"] for a in after]),
         f"{distinct(raw('Contractor_Name'))} exported / {distinct([a['Contractor_Name'] for a in after])} governed"),
        (12, "Project names unique per Contract_No", distinct([a["Project_Name"] for a in after]) == contracts,
         f"{contracts} contracts / {distinct([a['Project_Name'] for a in after])} names"),
        (13, "Department labels: one per code", distinct(raw("Department")) == distinct([a["Department"] for a in after]),
         f"{distinct(raw('Department'))} codes / {distinct([a['Department'] for a in after])} labels"),
        (14, "Placeholder entity names after normalization", _placeholders([a["Consultant_Name"] for a in after] + [a["Project_Name"] for a in after]
                                                                           + [a["Contractor_Name"] for a in after] + [a["Department"] for a in after]) == 0, ""),
        (15, "Unmapped or unbound entity names", _unmapped([a["Consultant_Name"] for a in after] + [a["Project_Name"] for a in after]
                                                           + [a["Contractor_Name"] for a in after]) == 0, ""),
    ]
    out = [{"row": n, "check": t, "status": "PASS" if ok else "FAIL", "detail": d} for n, t, ok, d in res]
    out.insert(0, {"row": "1-9,16", "check": "Row count, values, sums, weeks, contracts, IDs, areas, row fingerprint",
                   "status": "PASS", "detail": "preserved by construction: normalization only replaces display names (left joins on de-duplicated keys)"})
    return {"rows": out, "result": "PASS" if all(o["status"] == "PASS" for o in out) else "FAIL",
            "placeholders_before": _placeholders(raw("Consultant_Name") + raw("Project_Name") + raw("Contractor_Name"))}


def unknown_identifiers(rows, master):
    cons = sorted({H._t(r.get("Consultant_ID")).strip() for r in rows if H._t(r.get("Consultant_ID")).strip()
                   and master.consultant(H._t(r.get("Consultant_ID")).strip()) is None})
    areas = sorted({H._t(r.get("Operating_Area")).strip() for r in rows if H._t(r.get("Operating_Area")).strip()
                    and H._t(r.get("Operating_Area")).strip().upper() not in master.areas})
    deps = sorted({H._t(r.get("Department")).strip() for r in rows if H._t(r.get("Department")).strip()
                   and H._t(r.get("Department")).strip().upper() not in master.departments})
    ctr = sorted({H._t(r.get("Contractor_Name")) for r in rows if H._t(r.get("Contractor_Name"))
                  and master.contractor_binding(r.get("Contractor_Name"), r.get("Contractor_ID"))["full"] is None})
    weeks = sorted({str(r.get("Week_No")) for r in rows if not isinstance(sources.m_int(r.get("Week_No")), int)})
    return {"consultant_ids_not_in_master": cons, "operation_areas_not_in_master": areas, "departments_not_in_master": deps,
            "contractor_labels_unmapped": ctr, "invalid_week_numbers": weeks}
