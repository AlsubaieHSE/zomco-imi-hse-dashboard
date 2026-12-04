"""Field-level and aggregate reconciliation of the consolidated exports against the original source exports.

Field classes (every export column belongs to exactly one):
  business  - must be identical (numbers compared as numbers, text exactly): IDs, codes, week, values, targets,
              corrective-action fields, provenance flag, Record_Key, Week_Label, KPI_Name;
  derived   - Achievement_Pct / Status_Key / RAG_Status: identical when carried from an unchanged source record;
              a recomputed Achievement_Pct may differ by at most 0.01 (documented 2-dp rounding);
  label     - Consultant_Name / Project_Name / Contractor_Name: must equal the governed label (governed mode) or
              the source label (source mode);
  lineage   - Source_File: must equal the generated workbook file name (the original value is reported);
  additive  - Contractor_ID: must equal the governed contractor ID of the row.
"""
import collections

from . import excelcalc as xc, history as H, sources

BUSINESS = ["Record_Key", "Consultant_ID", "Contract_No", "Operating_Area", "Department", "Performance_Profile", "KPI_Code", "Source_ID",
            "KPI_Name", "Reporting_Year", "Week_No", "Week_Label", "KPI_Value", "Target", "Deficiency", "Corrective_Action",
            "Action_Owner", "Due_Date", "Closure_Status", "Demo_Flag"]
NUMERIC = {"Source_ID", "Reporting_Year", "Week_No", "KPI_Value", "Target", "Achievement_Pct", "Status_Key"}
DERIVED = ["Achievement_Pct", "Status_Key", "RAG_Status"]
LABEL = ["Consultant_Name", "Project_Name", "Contractor_Name"]
LINEAGE = ["Source_File"]
ADDITIVE = ["Contractor_ID"]


def _same(col, a, b, tol=0.0):
    a, b = "" if a is None else str(a), "" if b is None else str(b)
    if col in NUMERIC:
        na, nb = sources.m_number(a), sources.m_number(b)
        if na is None or nb is None:
            return na is None and nb is None
        if isinstance(na, tuple) or isinstance(nb, tuple):
            return a == b
        return abs(na - nb) <= tol
    if col == "Due_Date":
        da, _ = sources.parse_date_text(a)
        db, _ = sources.parse_date_text(b)
        if da is not None and db is not None and not isinstance(da, tuple) and not isinstance(db, tuple):
            return da == db
    return a == b


def expected_labels(row, master, projects, mode):
    """Governed labels for one ORIGINAL source row (per row, not per contract)."""
    if mode != "governed":
        return {c: row.get(c) for c in LABEL}, None
    cid = H._t(row.get("Consultant_ID")).strip()
    cname = master.consultant_name(cid) or row.get("Consultant_Name")
    p = projects.get(row.get("Contract_No")) or {}
    pname = p.get("Project_Name_Governed") or row.get("Project_Name")
    cb = master.contractor_binding(row.get("Contractor_Name"), row.get("Contractor_ID"))
    mapped = cb["Contractor_ID"] is not None and cb["full"] is not None
    ctr = cb["display"] if mapped else row.get("Contractor_Name")
    return {"Consultant_Name": cname, "Project_Name": pname, "Contractor_Name": ctr}, (cb["Contractor_ID"] or "")


def reconcile(original_rows, new_rows, target_week, regenerated, master, projects, mode, workbook_files):
    """original_rows / new_rows: list of row dicts (CSV text). regenerated: set of consultant IDs whose target week was replaced."""
    rep = {"target_week": target_week, "mode": mode, "classes": {}, "target": {}, "history": {}, "aggregate": {}, "samples": []}
    orig_by = collections.defaultdict(list)
    new_by = collections.defaultdict(list)
    for r in original_rows:
        orig_by[H.grain_key(r)].append(r)
    for r in new_rows:
        new_by[H.grain_key(r)].append(r)

    def counts():
        return collections.Counter()

    tgt = {"source_rows": 0, "matched": 0, "missing_in_new": 0, "extra_in_new": 0, "duplicates_in_new": 0}
    hist = {"rows": 0, "matched": 0, "missing_in_new": 0, "extra_in_new": 0}
    mism = {"business": counts(), "derived": counts(), "label": counts(), "lineage": counts(), "additive": counts()}
    blanks = {"source_blank_values": 0, "new_blank_values": 0, "blank_to_value": 0, "value_to_blank": 0}

    def compare(o, n, is_target):
        out = []
        for c in BUSINESS:
            if c in n and not _same(c, o.get(c), n.get(c)):
                mism["business"][c] += 1
                out.append(("business", c, o.get(c), n.get(c)))
        if is_target:
            for c in DERIVED:
                tol = 0.01 if c == "Achievement_Pct" else 0.0
                if not _same(c, o.get(c), n.get(c), tol):
                    mism["derived"][c] += 1
                    out.append(("derived", c, o.get(c), n.get(c)))
            if not _same("Source_File", workbook_files.get(H._t(o.get("Consultant_ID")).strip()), n.get("Source_File")):
                mism["lineage"]["Source_File"] += 1
                out.append(("lineage", "Source_File", workbook_files.get(H._t(o.get("Consultant_ID")).strip()), n.get("Source_File")))
        else:
            for c in DERIVED + LINEAGE:
                if not _same(c, o.get(c), n.get(c)):
                    mism["derived" if c in DERIVED else "lineage"][c] += 1
                    out.append(("history", c, o.get(c), n.get(c)))
        exp, ctr_id = expected_labels(o, master, projects, mode)
        for c in LABEL:
            if H._t(exp[c]) != H._t(n.get(c)):
                mism["label"][c] += 1
                out.append(("label", c, exp[c], n.get(c)))
        if "Contractor_ID" in n and mode == "governed":
            if H._t(ctr_id) != H._t(n.get("Contractor_ID")):
                mism["additive"]["Contractor_ID"] += 1
                out.append(("additive", "Contractor_ID", ctr_id, n.get("Contractor_ID")))
        ov, nv = H._t(o.get("KPI_Value")).strip(), H._t(n.get("KPI_Value")).strip()
        blanks["source_blank_values"] += int(ov == "")
        blanks["new_blank_values"] += int(nv == "")
        blanks["blank_to_value"] += int(ov == "" and nv != "")
        blanks["value_to_blank"] += int(ov != "" and nv == "")
        return out

    for key, olist in orig_by.items():
        is_target = key[4] is not None and key[3] is not None and key[3] * 100 + key[4] == target_week and key[0] in regenerated
        bucket = tgt if is_target else hist
        bucket["source_rows" if is_target else "rows"] += len(olist)
        nlist = new_by.get(key, [])
        if not nlist:
            bucket["missing_in_new"] += len(olist)
            rep["samples"].append({"type": "missing_in_new", "key": list(map(str, key))})
            continue
        if len(nlist) > 1 and is_target:
            tgt["duplicates_in_new"] += len(nlist) - 1
        for o, n in zip(olist, nlist):
            bucket["matched"] += 1
            for d in compare(o, n, is_target):
                if len(rep["samples"]) < 40:
                    rep["samples"].append({"type": d[0], "key": list(map(str, key)), "column": d[1], "expected": d[2], "found": d[3]})
    for key, nlist in new_by.items():
        olist = orig_by.get(key, [])
        if len(nlist) > len(olist):
            is_target = key[3] is not None and key[4] is not None and key[3] * 100 + key[4] == target_week
            (tgt if is_target else hist)["extra_in_new"] += len(nlist) - len(olist)
    rep["target"] = tgt
    rep["history"] = hist
    rep["classes"] = {k: dict(v) for k, v in mism.items()}
    rep["missing_values"] = blanks

    # aggregates per consultant x week (original vs new)
    def agg(rows):
        a = collections.defaultdict(lambda: {"rows": 0, "values": 0, "sum_value": 0.0, "sum_target": 0.0, "sum_achievement": 0.0, "contracts": set()})
        for r in rows:
            k = (H._t(r.get("Consultant_ID")).strip(), H.week_key_of(r))
            d = a[k]
            d["rows"] += 1
            v = sources.m_number(r.get("KPI_Value"))
            if isinstance(v, float):
                d["values"] += 1
                d["sum_value"] += v
            t = sources.m_number(r.get("Target"))
            d["sum_target"] += t if isinstance(t, float) else 0
            ac = sources.m_number(r.get("Achievement_Pct"))
            d["sum_achievement"] += ac if isinstance(ac, float) else 0
            d["contracts"].add(H._t(r.get("Contract_No")).strip())
        return a

    ao, an = agg(original_rows), agg(new_rows)
    agg_rows, agg_fail = [], 0
    for k in sorted(set(ao) | set(an), key=lambda x: (x[0], x[1] or 0)):
        o, n = ao.get(k), an.get(k)
        if o is None or n is None:
            agg_fail += 1
            agg_rows.append({"consultant": k[0], "week": k[1], "status": "MISSING " + ("NEW" if n is None else "ORIGINAL")})
            continue
        ok = (o["rows"] == n["rows"] and o["values"] == n["values"] and o["contracts"] == n["contracts"]
              and abs(o["sum_value"] - n["sum_value"]) <= 1e-6 * max(1, abs(o["sum_value"]))
              and abs(o["sum_target"] - n["sum_target"]) <= 1e-6 * max(1, abs(o["sum_target"]))
              and abs(o["sum_achievement"] - n["sum_achievement"]) <= 0.01 * max(1, o["rows"]))
        agg_fail += int(not ok)
        agg_rows.append({"consultant": k[0], "week": k[1], "rows": [o["rows"], n["rows"]], "values": [o["values"], n["values"]],
                         "sum_value": [round(o["sum_value"], 6), round(n["sum_value"], 6)],
                         "sum_target": [round(o["sum_target"], 6), round(n["sum_target"], 6)],
                         "contracts": [len(o["contracts"]), len(n["contracts"])], "status": "MATCH" if ok else "DIFFERENT"})
    rep["aggregate"] = {"groups": len(agg_rows), "differing_groups": agg_fail, "rows": agg_rows}

    def distinct(rows, col):
        return len({H._t(r.get(col)).strip() for r in rows if H._t(r.get(col)).strip()})

    tw_o = [r for r in original_rows if H.week_key_of(r) == target_week]
    tw_n = [r for r in new_rows if H.week_key_of(r) == target_week]
    rep["scope"] = {
        "target_week_rows": [len(tw_o), len(tw_n)],
        "target_week_contracts": [distinct(tw_o, "Contract_No"), distinct(tw_n, "Contract_No")],
        "target_week_consultants": [distinct(tw_o, "Consultant_ID"), distinct(tw_n, "Consultant_ID")],
        "target_week_kpis": [distinct(tw_o, "KPI_Code"), distinct(tw_n, "KPI_Code")],
        "target_week_contractor_labels": [distinct(tw_o, "Contractor_Name"), distinct(tw_n, "Contractor_Name")],
        "all_weeks": [len({H.week_key_of(r) for r in original_rows}), len({H.week_key_of(r) for r in new_rows})],
        "all_rows": [len(original_rows), len(new_rows)],
        "reference_expectation": {"projects": 99, "consultants": 20, "contractors": 12, "kpis": 123,
                                  "note": "expectations from the brief - not verified source facts; shown for comparison only"},
    }
    b = rep["classes"]
    rep["result"] = {
        "target_week_business_values": "PASS" if (tgt["missing_in_new"] == 0 and tgt["extra_in_new"] == 0 and tgt["duplicates_in_new"] == 0
                                                  and not b["business"] and tgt["source_rows"] > 0) else "FAIL",
        "target_week_derived_values": "PASS" if not b["derived"] else "FAIL",
        "entity_labels": "PASS" if not b["label"] and not b["additive"] else "FAIL",
        "lineage": "PASS" if not b["lineage"] else "FAIL",
        "historical_preservation": "PASS" if (hist["missing_in_new"] == 0 and hist["extra_in_new"] == 0 and hist["matched"] == hist["rows"]) else "FAIL",
        "missing_value_preservation": "PASS" if (blanks["blank_to_value"] == 0 and blanks["value_to_blank"] == 0) else "FAIL",
        "aggregate": "PASS" if agg_fail == 0 else "FAIL",
    }
    if tgt["source_rows"] == 0:
        rep["result"]["target_week_business_values"] = "NOT TESTED - no source rows for the target week"
    return rep
