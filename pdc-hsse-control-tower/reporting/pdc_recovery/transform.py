"""Recovered V2 sources -> a V3.0 data root (the files the existing Power BI queries and the V3.0 generator read).

Every output field has one of four provenances (written to FIELD_PROVENANCE.csv and TRANSFORMATION_SPEC.md):
  COPIED     - the recovered cell value, unchanged
  GOVERNED   - replaced by the V2.4.1 governed entity master (by technical ID; the source label is kept in the mapping)
  DERIVED    - computed from copied fields by an existing documented rule (named in the provenance row)
  NOT IN SOURCE - left blank; never invented
"""
import collections
import datetime as dt
import os
import shutil
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from pdc_reporting import contract as C, entities as E, excelcalc as X, textio  # noqa: E402

from . import sources as S  # noqa: E402

WEEK_LABEL_YEAR = 2026
DEMO_FLAG = "DEMO"
RECORD_KEY_TEMPLATE = "{C}|{P}|{K}|{Y}|{W2}"
ROUTE_MAP = {"Current Consultant Input": ("Consultant-entered", "V2 'Current Consultant Input'"),
             "Mixed": ("Consultant-entered", "V2 'Mixed' (V2 counted it as a consultant input)"),
             "System": ("External system", "V2 'System'"),
             "Central": ("Central source", "V2 'Central'"),
             "Derived": ("Calculated", "V2 'Derived'")}
RECOVERED_STATUS = "Recovered V2 - in force for W39"

EXPORT_PROVENANCE = [
    ("Record_Key", "DERIVED", "technical key {Consultant_ID}|{Contract_No}|{KPI_Code}|{Year}|{Week:00}; the V2 export had no key"),
    ("Consultant_ID", "COPIED", "project sheet F5 (= Portfolio Summary B3)"),
    ("Consultant_Name", "GOVERNED", "consultants_master.csv by Consultant_ID (identical to the recovered name for all 20)"),
    ("Contract_No", "COPIED", "project sheet name / B4"),
    ("Project_Name", "COPIED", "recovered prototype label (project sheet B5); the model and the generator display the V2.4.1 governed name"),
    ("Contractor_Name", "GOVERNED", "contractors_master.csv display name of the recovered Contractor_ID (fictional); the recovered label is kept only in the mapping"),
    ("Operating_Area", "COPIED", "Data_Export Operating_Area (= project sheet D4)"),
    ("Department", "COPIED", "Data_Export Department code"),
    ("Performance_Profile", "COPIED", "Data_Export Performance_Profile"),
    ("KPI_Code", "COPIED", "KPI Master (Technical) column A, by row position (verified against the Data_Export KPI_Code)"),
    ("Source_ID", "COPIED", "KPI Master (Technical) Source_ID"),
    ("KPI_Name", "COPIED", "project sheet column A"),
    ("Reporting_Year", "COPIED", "Portfolio Summary B5"),
    ("Week_No", "COPIED", "Portfolio Summary B6"),
    ("Week_Label", "COPIED", "Portfolio Summary B7"),
    ("KPI_Value", "COPIED", "project sheet column G (the consultant's input cell); blank stays blank"),
    ("Target", "COPIED", "project sheet column E"),
    ("Achievement_Pct", "DERIVED", "FactKPI baseline rule (ratio = value/target; lower-is-better inverted) x 100, 2 dp; the model recomputes its own"),
    ("Status_Key", "DERIVED", "FactKPI baseline rule: ratio >= 1 -> 1, >= 0.9 -> 2, else 3"),
    ("RAG_Status", "DERIVED", "label of Status_Key (On Target / At Risk / Critical)"),
    ("Deficiency", "COPIED", "project sheet column J"),
    ("Corrective_Action", "COPIED", "project sheet column K"),
    ("Action_Owner", "COPIED", "project sheet column L"),
    ("Due_Date", "COPIED", "project sheet column M (ISO date)"),
    ("Closure_Status", "NOT IN SOURCE", "the V2 workbook has no closure field"),
    ("Source_File", "COPIED", "recovered workbook file name"),
    ("Demo_Flag", "DERIVED", "'DEMO': every recovered sheet states 'PROTOTYPE / SYNTHETIC'"),
    ("Contractor_ID", "COPIED", "data.json project ctrId (the recovered technical contractor ID; consistent with the workbook label for all 99)"),
]


def _iso(v):
    if v in (None, ""):
        return ""
    if isinstance(v, (dt.datetime, dt.date)):
        return (v.date() if isinstance(v, dt.datetime) else v).isoformat()
    return X.iso_date(v)


def _num(v):
    return "" if v in (None, "") else (int(v) if isinstance(v, float) and v.is_integer() else v)


def _xlsx(path, sheet, title_rows, header, rows, prov_header=None, prov_rows=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for i, t in enumerate(title_rows, 1):
        ws.cell(i, 1, t)
    hr = len(title_rows) + 1
    for j, h in enumerate(header, 1):
        ws.cell(hr, j, h)
    for i, r in enumerate(rows, hr + 1):
        for j, v in enumerate(r, 1):
            ws.cell(i, j, None if v == "" else v)
    if prov_rows:
        p = wb.create_sheet("Field_Provenance")
        for j, h in enumerate(prov_header, 1):
            p.cell(1, j, h)
        for i, r in enumerate(prov_rows, 2):
            for j, v in enumerate(r, 1):
                p.cell(i, j, v)
    wb.properties.creator = "pdc_recovery"
    wb.properties.created = wb.properties.modified = dt.datetime(2026, 1, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb.save(path)


def _withheld(file, sheet, cell, value):
    """Organization labels of the prototype are real company names attached to synthetic data: they are not reproduced.
    The cell reference keeps the mapping traceable for anyone holding the original workbook."""
    if value in (None, ""):
        return ""
    return f"WITHHELD - real organization label; see {file} > '{sheet}'!{cell}"


def transform(workbook_dir, datajson_path, master_dir, out, contract=None):
    """Write <out>/Data (a pDataRoot) and <out>/records (mapping, provenance, inventory). Returns a summary dict."""
    contract = contract or C.load()
    if os.path.exists(out) and os.listdir(out):
        raise SystemExit(f"refused: output folder is not empty: {out}")
    data, rec = os.path.join(out, "Data"), os.path.join(out, "records")
    files = sorted(f for f in os.listdir(workbook_dir) if f.endswith("_Weekly_KPI_Input_V2.xlsx"))
    W = [S.read_workbook(os.path.join(workbook_dir, f)) for f in files]
    D = S.read_datajson(datajson_path)
    master = E.Master(master_dir, contract)
    issues = [i for w in W for i in w["issues"]]
    km = W[0]["kpi_master"]
    if not all(w["kpi_master"] == km for w in W):
        issues.append("KPI Master (Technical) differs between workbooks")
    kd = {k["code"]: k for k in D["kpis"]}
    pj = {p["no"]: p for p in D["projects"]}

    # ---------------------------------------------------------------- consultant exports (27 columns + Contractor_ID)
    cols = C.export_columns(contract) + [c["name"] for c in contract["data_export"]["additive_columns"]]
    mapping, all_rows = [], []
    for w in W:
        c = w["consultant"]
        cid = c["Consultant_ID"]
        gov_c = master.consultants.get(cid.upper()) if hasattr(master, "consultants") else None
        cname = (gov_c or {}).get("Consultant_Name") or c["Consultant_Name"]
        de = {(str(r["Contract_No"]), r["KPI_Code"]): r for r in w["data_export"]}
        hdr = {p["Contract_No"]: p for p in w["projects"]}
        rows = []
        for i in w["inputs"]:
            key = (i["Contract_No"], i["KPI_Code"])
            x = de[key]
            ctr_id = pj[i["Contract_No"]]["ctrId"]
            gov_ctr = master.contractors.get(ctr_id.upper())
            m = next(m for m in km if m["KPI_Code"] == i["KPI_Code"])
            val, tgt = i["Actual_Value"], i["Target"]
            ratio = X.achievement_ratio(val if val not in (None, "") else None, tgt, i["Performance_Direction"])
            pct = X.achievement_pct(ratio)
            sk = X.status_key(ratio, pct, "ratio")
            r = {"Record_Key": X.key_from_template(RECORD_KEY_TEMPLATE, cid, i["Contract_No"], i["KPI_Code"], c["Reporting_Year"], c["Week_No"]),
                 "Consultant_ID": cid, "Consultant_Name": cname, "Contract_No": i["Contract_No"],
                 "Project_Name": hdr[i["Contract_No"]]["Project_Name"], "Contractor_Name": gov_ctr["Contractor_Name"],
                 "Operating_Area": x["Operating_Area"], "Department": x["Department"], "Performance_Profile": x["Performance_Profile"],
                 "KPI_Code": i["KPI_Code"], "Source_ID": m["Source_ID"], "KPI_Name": i["KPI_Name"],
                 "Reporting_Year": c["Reporting_Year"], "Week_No": c["Week_No"], "Week_Label": c["Week_Label"],
                 "KPI_Value": _num(val), "Target": _num(tgt), "Achievement_Pct": "" if pct is None else pct,
                 "Status_Key": "" if sk is None else sk, "RAG_Status": X.rag_label(sk),
                 "Deficiency": i["Deficiency"] or "", "Corrective_Action": i["Corrective_Action"] or "",
                 "Action_Owner": i["Action_Owner"] or "", "Due_Date": _iso(i["Due_Date"]), "Closure_Status": "",
                 "Source_File": w["file"], "Demo_Flag": DEMO_FLAG, "Contractor_ID": ctr_id}
            rows.append([r[k] for k in cols])
            all_rows.append(r)
        textio.write_csv(os.path.join(data, "source", "Consultants", cid, "Data_Export.csv"), cols, rows)
        for p in w["projects"]:
            gov_ctr = master.contractors.get(pj[p["Contract_No"]]["ctrId"].upper())
            mapping.append({"Contract_No": p["Contract_No"], "Consultant_ID": cid, "Consultant_Name_Source": p["Consultant_Name"],
                            "Consultant_Name_Governed": cname, "Consultant_Company_Source": _withheld(w["file"], p["Sheet"], "H6", p["Consultant_Company_Source"]),
                            "Consultant_Company_Governed": "", "Project_Name_Source": p["Project_Name"],
                            "Site_Location_Source": p["Site_Location"], "Operation_Area": p["Operation_Area"],
                            "Department_Source_Display": p["Department_Display"],
                            "Department_Code": de[(p["Contract_No"], km[0]["KPI_Code"])]["Department"],
                            "Contractor_Name_Source": _withheld(w["file"], p["Sheet"], "D5", p["Contractor_Name_Source"]), "Contractor_ID": pj[p["Contract_No"]]["ctrId"],
                            "Contractor_Name_Governed": gov_ctr["Contractor_Name"],
                            "Project_Status_Source": de[(p["Contract_No"], km[0]["KPI_Code"])]["Project_Status"],
                            "Workbook_File": w["file"], "Sheet": p["Sheet"]})

    # ---------------------------------------------------------------- frozen project master (V2.4.1 binding, recovered status)
    mdir = os.path.join(data, "master")
    os.makedirs(mdir)
    for fn in sorted(os.listdir(master_dir)):
        if fn.endswith((".csv", ".json")) and fn != "projects_master.csv":
            shutil.copyfile(os.path.join(master_dir, fn), os.path.join(mdir, fn))
    bound = E.bind_projects([{k: (None if v == "" else str(v)) for k, v in r.items()} for r in all_rows], master)
    status = {m["Contract_No"]: m["Project_Status_Source"] for m in mapping}
    for p in bound.values():
        p["Project_Status"] = status.get(p["Contract_Key"]) or p.get("Project_Status")
    current = collections.defaultdict(set)
    for r in all_rows:
        current[r["Contract_No"]].add(r["Consultant_ID"])
    header, kept, appended = E.freeze_rows(bound, master, {k: sorted(v) for k, v in current.items()})
    textio.write_csv(os.path.join(mdir, "projects_master.csv"), header, kept + appended)
    gov = {r[0]: dict(zip(header, r)) for r in appended}
    for m in mapping:
        g = gov.get(m["Contract_No"], {})
        m.update(Project_Name_Governed=g.get("Project_Name", ""), Site_Location_Governed=g.get("Site_Location", ""),
                 Project_Binding_Method=g.get("Project_Binding_Method", "NOT FROZEN"))

    # ---------------------------------------------------------------- KPI master workbook (01 KPI Master + 03 Submission Calendar)
    kcols = [c["name"] for c in contract["kpi_master"]["columns"]]
    krows = []
    for m in km:
        j = kd[m["KPI_Code"]]
        v = {"KPI_Code": m["KPI_Code"], "Source_ID": m["Source_ID"], "Data_Sheet_KPI_Name": m["KPI_Name"],
             "Definition_Sheet_KPI_Name": m["KPI_Name"], "Description": m["Description"], "KPI_Domain": m["Domain"],
             "Department": m["Department"], "Frequency": m["Frequency"], "Proposed_Unit_Review": m["Unit"],
             "Performance_Direction": m["Performance_Direction"], "Target": m["Target"],
             "Evidence_Requirement": m["Evidence_Requirement"],
             "Issue_Note": "Recovered from the V2 demonstration workbooks (DEMO); unit 'Proposed' as recorded" if j.get("unitProposed") else
                           "Recovered from the V2 demonstration workbooks (DEMO)",
             "Source_File": "KPI Master (Technical) of the recovered *_Weekly_KPI_Input_V2.xlsx workbooks"}
        krows.append([v.get(c, "") for c in kcols])
    kprov = [[c, "COPIED" if c in ("KPI_Code", "Source_ID", "Description", "KPI_Domain", "Department", "Frequency",
                                    "Proposed_Unit_Review", "Performance_Direction", "Target", "Evidence_Requirement") else
              ("COPIED (same recovered name)" if c.endswith("KPI_Name") else ("DERIVED (provenance text)" if c in ("Issue_Note", "Source_File")
                                                                              else "NOT IN SOURCE - blank"))] for c in kcols]
    lists = openpyxl.load_workbook(os.path.join(workbook_dir, files[0]), data_only=True)["Lists (Technical)"]
    weeks = [(lists.cell(r, 1).value, lists.cell(r, 2).value) for r in range(2, lists.max_row + 1)
             if isinstance(lists.cell(r, 1).value, int)]
    ccols = [c["name"] for c in contract["calendar"]["columns"]]
    crows = [[{"Week_No": n, "Week_Label": lab, "Reporting_Year": WEEK_LABEL_YEAR,
               "Notes": "Recovered week list (Lists (Technical)); dates and cut-off not in the recovered sources"}.get(c, "")
              for c in ccols] for n, lab in weeks]
    cprov = [[c, {"Week_No": "COPIED", "Week_Label": "COPIED", "Reporting_Year": "COPIED (workbook reporting year, Portfolio Summary B5)",
                  "Notes": "DERIVED (provenance text)"}.get(c, "NOT IN SOURCE - blank (no cut-off: 'Not Defined — Submission Cut-off Pending')")]
             for c in ccols]
    kpath = os.path.join(data, "source", "PDC_KPI_Dashboard_DEMO.xlsx")
    _xlsx(kpath, "01 KPI Master", ["PDC KPI Master - RECOVERED (V2 demonstration workbooks, DEMO)",
                                   "Reconstructed by pdc_recovery; see Field_Provenance", "", ""], kcols, krows, ["Column", "Provenance"], kprov)
    wb = openpyxl.load_workbook(kpath)
    ws = wb.create_sheet("03 Submission Calendar", 1)
    for i, t in enumerate(["Submission calendar - RECOVERED week list", "Week dates and cut-offs were not in the recovered sources", "", ""], 1):
        ws.cell(i, 1, t)
    for j, h in enumerate(ccols, 1):
        ws.cell(5, j, h)
    for i, r in enumerate(crows, 6):
        for j, v in enumerate(r, 1):
            ws.cell(i, j, None if v == "" else v)
    p = wb["Field_Provenance"]
    base = p.max_row + 2
    p.cell(base, 1, "03 Submission Calendar")
    for i, (c, pv) in enumerate(cprov, base + 1):
        p.cell(i, 1, c)
        p.cell(i, 2, pv)
    wb.save(kpath)

    # ---------------------------------------------------------------- governance (Change Log)
    gcols = [c["name"] for c in contract["governance"]["columns"]]
    grows = [[{"KPI_Code": m["KPI_Code"], "KPI_Name": m["KPI_Name"], "KPI_Domain": m["Domain"],
               "Old_Direction": m["Performance_Direction"], "New_Direction": m["Performance_Direction"],
               "Rated_in_RAG": "Yes" if kd[m["KPI_Code"]]["rated"] else "No",
               "Action": "No direction change recorded in the recovered sources",
               "Reason": "Recovered: direction = KPI Master (Technical); rated flag = data.json kpis[].rated (DEMO)",
               "Current_Target": m["Target"]}.get(c, "") for c in gcols] for m in km]
    gprov = [[c, {"Old_Direction": "COPIED (no earlier direction recovered - same as current)",
                  "Rated_in_RAG": "COPIED from data.json kpis[].rated", "Action": "DERIVED (provenance text)",
                  "Reason": "DERIVED (provenance text)"}.get(c, "COPIED")] for c in gcols]
    _xlsx(os.path.join(data, "documentation", "KPI_Direction_Change_Log.xlsx"), "Change Log",
          ["KPI direction change log - RECOVERED state (DEMO)", "No change history was recovered; see Field_Provenance", ""],
          gcols, grows, ["Column", "Provenance"], gprov)

    # ---------------------------------------------------------------- routing (recovered V2 routes, never 'Approved')
    from pdc_reporting import kpis as K
    rrows = [[m["KPI_Code"], ROUTE_MAP[m["V2_Input_Route"]][0], "", "", "", "PENDING", "Y" if m["Mandatory_Role"] in ("Yes", "Support") else "",
              RECOVERED_STATUS, "", f"{ROUTE_MAP[m['V2_Input_Route']][1]}; V2 entry rule: {m['V2_Entry_Rule']}"] for m in km]
    textio.write_csv(os.path.join(mdir, K.ROUTING_FILE), K.ROUTING_COLUMNS, rrows)

    # ---------------------------------------------------------------- recovered W39 submission register (12 columns + audit)
    reg_cols = C.register_columns(contract)
    from pdc_reporting import registers as REG
    reg = []
    for w in W:
        st = S.recompute_project_status(w)
        for p in w["projects"]:
            s = st[p["Contract_No"]]
            reg.append({"Consultant_ID": w["consultant"]["Consultant_ID"], "Contract_No": p["Contract_No"],
                        "Reporting_Year": w["consultant"]["Reporting_Year"], "Week_No": w["consultant"]["Week_No"],
                        "Workbook_Received": "Y", "Required_Inputs": s["Required"], "Completed_Inputs": s["Entered"],
                        "Evidence_Required": "", "Evidence_Referenced": s["Evidence"], "Local_Validation_Status": s["Readiness"],
                        "Submitted_DateTime": "", "Workbook_File": w["file"],
                        "Register_Record_Type": "RECOVERED V2 W39 package (DEMO) - workbook present in the recovered package",
                        "Values_Entered": s["Entered"], "KPI_Rows": s["Total"],
                        "Cutoff_Status": "Not Defined — Submission Cut-off Pending", "Generator_Version": "pdc_recovery"})
    textio.write_csv(os.path.join(data, "source", "Consultants", "Submission_Register.csv"), reg_cols + REG.AUDIT_COLUMNS,
                     [[r.get(c, "") for c in reg_cols + REG.AUDIT_COLUMNS] for r in reg])

    # ---------------------------------------------------------------- records
    mcols = list(mapping[0].keys())
    textio.write_csv(os.path.join(rec, "ORIGINAL_TO_NORMALIZED_MAPPING.csv"), mcols, [[m[c] for c in mcols] for m in mapping])
    textio.write_csv(os.path.join(rec, "FIELD_PROVENANCE_Data_Export.csv"), ["Column", "Provenance", "Source / rule"], EXPORT_PROVENANCE)
    return {"workbooks": len(W), "export_rows": len(all_rows), "projects_frozen": len(appended), "issues": issues,
            "unbound": [m["Contract_No"] for m in mapping if not m["Project_Name_Governed"]], "kpis": len(km), "weeks_in_calendar": len(weeks),
            "register_rows": len(reg), "W": W, "D": D, "mapping": mapping, "rows": all_rows}
