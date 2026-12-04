"""TEST FIXTURE - a small, fully synthetic data root used only to self-test the reporting package.

Nothing in it is operational and nothing in it is taken from a real organisation:
  * consultants TST-01..TST-04 ('Fixture Consultant ...'), contractors CTR-01..CTR-08 ('Fixture Contractor nn'),
    a fixture project catalogue ('Fixture Project ...') - a separate master, never the governed V2.4.1 master;
  * KPI codes TK01..TK08 ('TEST KPI nn'), each defined as 'TEST FIXTURE - not a PDC KPI';
  * contracts TEST-C-001..TEST-C-008, weeks 2026-W37..W39, values from a fixed arithmetic rule (no randomness);
  * Demo_Flag = TEST on every row.
The fixture exercises every mechanism the real sources need: placeholder source labels, the contractor suffix rule
and the source map, an assignment change between weeks, blank values, a zero target, 'lower is better' KPIs, a
non-ISO due date, a file without BOM / with LF line ends. The fixture is never copied into a release data folder.
"""
import datetime as dt
import os

import xlsxwriter

from . import excelcalc as xc, textio

FLAG = "TEST"
YEAR = 2026
HISTORY_WEEKS = (37, 38, 39)
CALENDAR_WEEKS = range(36, 43)
BLANK_RAG = "No Data"
KPIS = [  # code, source id, direction, target, unit, domain
    ("TK01", 9001, "Higher is better", 100, "%", "Fixture domain A"),
    ("TK02", 9002, "Lower is better", 2, "count", "Fixture domain A"),
    ("TK03", 9003, "Higher is better", 95, "%", "Fixture domain B"),
    ("TK04", 9004, "Lower is better", 0, "count", "Fixture domain B"),
    ("TK05", 9005, "Higher is better", 10, "count", "Fixture domain C"),
    ("TK06", 9006, "Higher is better", 1, "Y/N", "Fixture domain C"),
    ("TK07", 9007, "Lower is better", 5, "count", "Fixture domain D"),
    ("TK08", 9008, "Higher is better", None, "count", "Fixture domain D"),
]
CONSULTANTS = [("TST-01", "Fixture Consultant Alpha"), ("TST-02", "Fixture Consultant Bravo"),
               ("TST-03", "Fixture Consultant Charlie"), ("TST-04", "Fixture Consultant Delta")]
CONTRACTS = [  # contract, area, department, exported contractor label, consultant per week
    ("TEST-C-001", "COA", "Generals", "Demo Contractor A", {37: "TST-01", 38: "TST-01", 39: "TST-01"}),
    ("TEST-C-002", "COA", "REN", "Demo Contractor B", {37: "TST-01", 38: "TST-01", 39: "TST-01"}),
    ("TEST-C-003", "EOA", "Thermal", "Demo Contractor C", {37: "TST-01", 38: "TST-01", 39: "TST-02"}),
    ("TEST-C-004", "EOA", "Generals", "Demo Contractor D", {37: "TST-02", 38: "TST-02", 39: "TST-02"}),
    ("TEST-C-005", "SOA", "REI", "Legacy Label Five", {37: "TST-02", 38: "TST-02", 39: "TST-02"}),
    ("TEST-C-006", "WOA", "REN", "Demo Contractor F", {37: "TST-03", 38: "TST-03", 39: "TST-03"}),
    ("TEST-C-007", "WOA", "REN", "Demo Contractor G", {37: "TST-03", 38: "TST-03", 39: "TST-03"}),
    ("TEST-C-008", "COA", "Generals", "Demo Contractor A", {37: "TST-03", 38: "TST-03", 39: "TST-03"}),
]
AREAS = [("COA", "Central Operation Area", "Central"), ("EOA", "Eastern Operation Area", "Eastern"),
         ("SOA", "Southern Operation Area", "Southern"), ("WOA", "Western Operation Area", "Western")]
DEPARTMENTS = [("Generals", "General & New Business", "General & New Business"), ("REN", "Renewable Energy", "Renewable Energy"),
               ("REI", "Reinforcement", "Reinforcement"), ("Thermal", "Thermal Projects", "Thermal Projects")]


def week_start(week):
    return dt.datetime(2025, 12, 29) + dt.timedelta(days=7 * (week - 1))        # ISO week 1 of 2026 starts 2025-12-29


def week_label(week):
    return f"W{week:02d} {YEAR}"


def kpis_for(ci):
    return KPIS if ci % 3 != 2 else KPIS[:6]


def value_for(ci, ki, week):
    """Deterministic synthetic value; None = missing (stays missing)."""
    if (ci + ki + week) % 9 == 0:
        return None
    base = (ci * 7 + ki * 3 + week * 5) % 11
    return {0: 85 + base * 2, 1: base % 4, 2: 80 + base * 2 + 0.5, 3: base % 2, 4: base, 5: 1 if base % 3 else 0,
            6: base, 7: base * 1.5}[ki]


def record_key(cid, contract, code, week):
    return f"{cid}|{contract}|{code}|{YEAR}|W{week:02d}"


def source_rows(weeks=HISTORY_WEEKS):
    method = xc.Method(status_basis="ratio", blank_rag=BLANK_RAG)
    rows = []
    for ci, (contract, area, dept, ctr, by_week) in enumerate(CONTRACTS, start=1):
        for week in weeks:
            cid = by_week.get(week)
            if cid is None:
                continue
            for ki, (code, sid, direction, target, unit, domain) in enumerate(kpis_for(ci)):
                v = value_for(ci, ki, week)
                d = xc.derived(v, target, direction, None, method)
                critical = d["Status_Key"] == 3
                due = ""
                if critical:
                    due_d = week_start(week) + dt.timedelta(days=20)
                    due = due_d.strftime("%d/%m/%Y") if (ci, ki) == (2, 3) else due_d.date().isoformat()
                rows.append({
                    "Record_Key": record_key(cid, contract, code, week), "Consultant_ID": cid,
                    "Consultant_Name": f"Demo Consultant {cid[-2:]}", "Contract_No": contract,
                    "Project_Name": f"Demo Project {contract[-3:]}", "Contractor_Name": ctr, "Operating_Area": area,
                    "Department": dept, "Performance_Profile": "Fixture profile " + "AB"[ci % 2], "KPI_Code": code,
                    "Source_ID": str(sid), "KPI_Name": f"TEST KPI {code[-2:]}", "Reporting_Year": str(YEAR), "Week_No": str(week),
                    "Week_Label": week_label(week), "KPI_Value": xc.num_text(v) if v is not None else "",
                    "Target": xc.num_text(target) if target is not None else "",
                    "Achievement_Pct": xc.num_text(d["Achievement_Pct"]) if d["Achievement_Pct"] != "" else "",
                    "Status_Key": str(d["Status_Key"]) if d["Status_Key"] != "" else "", "RAG_Status": d["RAG_Status"],
                    "Deficiency": "Fixture deficiency text" if critical else "", "Corrective_Action": "Fixture action text" if critical else "",
                    "Action_Owner": "Fixture owner" if critical else "", "Due_Date": due, "Closure_Status": "Open" if critical else "",
                    "Source_File": f"{cid}_W{week:02d}_fixture.xlsm", "Demo_Flag": FLAG,
                })
    return rows


def _write_workbook(path, sheets):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb = xlsxwriter.Workbook(path)
    wb.set_properties({"title": "TEST FIXTURE", "created": dt.datetime(2026, 1, 1)})
    datef = wb.add_format({"num_format": "yyyy-mm-dd"})
    for name, (titles, hdr, data) in sheets.items():
        ws = wb.add_worksheet(name)
        for i, t in enumerate(titles):
            ws.write(i, 0, t)
        ws.write_row(len(titles), 0, hdr)
        for r, rec in enumerate(data, start=len(titles) + 1):
            for c, h in enumerate(hdr):
                v = rec.get(h)
                if v is None:
                    continue
                if isinstance(v, dt.datetime):
                    ws.write_datetime(r, c, v, datef)
                else:
                    ws.write(r, c, v)
    wb.close()


def build(root, contract):
    """Write the fixture data root. Returns a summary dict."""
    # ---- KPI master + calendar (one workbook, two sheets)
    km = contract["kpi_master"]
    kcols = [c["name"] for c in km["columns"]]
    krows = []
    for code, sid, direction, target, unit, domain in KPIS:
        krows.append({"KPI_Code": code, "Source_ID": sid, "Data_Sheet_KPI_Name": f"TEST KPI {code[-2:]}",
                      "Definition_Sheet_KPI_Name": f"TEST KPI {code[-2:]}", "Description": "TEST FIXTURE definition - not a PDC KPI",
                      "KPI_Domain": domain, "Indicator_Nature": "Fixture", "Business_Line": "Fixture", "Operating_Area": "ALL",
                      "Department": "ALL", "Mapping_Status": "Fixture", "Frequency": "Weekly",
                      "Calculation_Method": "TEST FIXTURE - synthetic", "Proposed_Unit_Review": unit, "Performance_Direction": direction,
                      "Target": target, "RAG_Thresholds": "Fixture", "Data_Owner": "Fixture owner", "Source_System": "Fixture",
                      "Evidence_Requirement": "Fixture evidence", "Data_Readiness_Score": 1, "Readiness_Status": "Fixture",
                      "Issue_Note": "", "Source_File": "fixture", "Dashboard_KPI_List": f"{code} - TEST KPI {code[-2:]}"})
    cal = contract["calendar"]
    ccols = [c["name"] for c in cal["columns"]]
    crows = [{"Week_No": w, "Week_Label": week_label(w), "Source_Column": f"Fixture column {w}", "Reporting_Year": YEAR,
              "Week_Start": week_start(w), "Week_End": week_start(w) + dt.timedelta(days=6), "Calculated_Status": "Fixture"}
             for w in CALENDAR_WEEKS]
    kfile = os.path.join(root, km["file"].replace("\\", "/"))
    _write_workbook(kfile, {km["sheet"]: (["TEST FIXTURE - KPI master", "Synthetic - not operational", "", ""], kcols, krows),
                            cal["sheet"]: (["TEST FIXTURE - submission calendar", "Cut-off intentionally blank", "", ""], ccols, crows)})
    gv = contract["governance"]
    gcols = [c["name"] for c in gv["columns"]]
    grows = [{"KPI_Code": code, "KPI_Name": f"TEST KPI {code[-2:]}", "KPI_Domain": domain, "Old_Direction": direction,
              "New_Direction": direction, "Rated_in_RAG": "No" if target is None else "Yes", "Action": "Fixture",
              "Reason": "TEST FIXTURE", "Current_Target": target} for code, sid, direction, target, unit, domain in KPIS]
    _write_workbook(os.path.join(root, gv["file"].replace("\\", "/")),
                    {gv["sheet"]: (["TEST FIXTURE - KPI direction change log", "Synthetic", ""], gcols, grows)})
    # ---- fixture entity master (never the governed master)
    m = os.path.join(root, "master")
    ent = "TEST FIXTURE - synthetic entity"
    textio.write_csv(os.path.join(m, "consultants_master.csv"), contract["entity_master"]["Entity_Consultants_Raw"]["columns"],
                     [[cid, name, name, name.replace("Fixture Consultant ", "Consultant "), "", ent, "Not applicable - fixture"]
                      for cid, name in CONSULTANTS])
    textio.write_csv(os.path.join(m, "contractors_master.csv"), contract["entity_master"]["Entity_Contractors_Raw"]["columns"],
                     [[f"CTR-{i:02d}", f"Fixture Contractor {i:02d}", f"Fixture Contractor {i:02d} (fictional)", f"Fixture {i:02d}",
                       ent, "Y", "None - fixture"] for i in range(1, 9)])
    textio.write_csv(os.path.join(m, "contractor_source_map.csv"), ["Source_Contractor_Name", "Contractor_ID"],
                     [["Legacy Label Five", "CTR-05"]])
    textio.write_csv(os.path.join(m, "departments_master.csv"), contract["entity_master"]["Entity_Departments_Raw"]["columns"],
                     [[c, n, s, ent] for c, n, s in DEPARTMENTS])
    textio.write_csv(os.path.join(m, "operation_areas_master.csv"), contract["entity_master"]["Entity_OperationAreas_Raw"]["columns"],
                     [[c, n, s, ent] for c, n, s in AREAS])
    cat = []
    for a, _, _ in AREAS:
        for d in [x[0] for x in DEPARTMENTS] + ["*"]:
            for slot in range(1, 6):
                tag = "ANY" if d == "*" else d.upper()[:3]
                cat.append([a, d, str(slot), f"Fixture Project {a}-{tag}-{slot:02d}", f"Fx {a}-{tag}-{slot:02d}", f"Fixture site {a}",
                            "Fixture type", "Fixture kV", ent])
    textio.write_csv(os.path.join(m, "project_name_catalogue.csv"), contract["entity_master"]["Entity_ProjectCatalogue_Raw"]["columns"], cat)
    from .entities import FROZEN_HEADER_V241
    textio.write_csv(os.path.join(m, "projects_master.csv"), FROZEN_HEADER_V241, [])
    # ---- consultant exports (one file per consultant, all weeks)
    cols = [c["name"] for c in contract["data_export"]["columns"]]
    rows = source_rows()
    folder = os.path.join(root, contract["data_export"]["folder"].replace("\\", "/"))
    by = {}
    for r in rows:
        by.setdefault(r["Consultant_ID"], []).append(r)
    for cid, rr in sorted(by.items()):
        p = os.path.join(folder, cid, contract["data_export"]["file_name"])
        if cid == "TST-03":          # tolerance check: no BOM, LF line ends
            os.makedirs(os.path.dirname(p), exist_ok=True)
            import csv
            import io
            buf = io.StringIO(newline="")
            w = csv.writer(buf, lineterminator="\n")
            w.writerow(cols)
            for r in rr:
                w.writerow([r[c] for c in cols])
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(buf.getvalue())
        else:
            textio.write_csv(p, cols, [[r[c] for c in cols] for r in rr])
    textio.write_text(os.path.join(root, "TEST_FIXTURE_README.txt"),
                      "TEST FIXTURE - synthetic data root generated by pdc_reporting selftest. Not operational data. "
                      "Do not copy into a Power BI data folder.\n")
    return {"rows": len(rows), "consultants": sorted(by), "contracts": [c[0] for c in CONTRACTS], "weeks": list(HISTORY_WEEKS),
            "kpis": [k[0] for k in KPIS]}


ROUTING_ROWS = [  # fixture-only approved routing (exercises the completeness path); never a PDC routing decision
    ["TK01", "Consultant-entered", "Fixture consultant", "ALL", "ALL", "Y", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK02", "Consultant-entered", "Fixture consultant", "ALL", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK03", "Consultant-entered", "Fixture consultant", "ALL", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK04", "Consultant-entered", "Fixture consultant", "ALL", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK05", "Consultant-entered", "Fixture consultant", "COA;EOA", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK06", "Consultant-entered", "Fixture consultant", "ALL", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK07", "Central source", "Fixture central owner", "ALL", "ALL", "N", "Y", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
    ["TK08", "Not applicable", "", "ALL", "ALL", "N", "N", "Approved", "FIXTURE-ONLY", "TEST FIXTURE"],
]


def filled_values(spec, week):
    """Values a 'consultant' enters in a new-week workbook (same deterministic rule), plus one synthetic evidence entry
    per project. Returns the spec with inputs filled - equivalent to typing the values in Excel and saving."""
    idx = {c[0]: i for i, c in enumerate(CONTRACTS, start=1)}
    kidx = {k[0]: i for i, k in enumerate(KPIS)}
    ev = []
    for p in spec["projects"]:
        ev.append({"Evidence_ID": f"EV-{p['Contract_No'][-3:]}-01", "Contract_No": p["Contract_No"], "KPI_Code": "TK01",
                   "Evidence_Type": "Inspection record", "Evidence_Reference": f"SYNTHETIC-REF-{p['Contract_No']}-W{week:02d}",
                   "Evidence_Date": week_start(week) + dt.timedelta(days=2), "Evidence_Status": "Referenced",
                   "Remarks": "SYNTHETIC evidence entry - test fixture", "Synthetic_Flag": "Y"})
    for r in spec["rows"]:
        if r["Input_Route"] not in ("Consultant-entered", "Pending classification"):
            continue                       # central / external / calculated / not-applicable KPIs are never typed in
        r["Actual_Value"] = value_for(idx[r["Contract_No"]], kidx[r["KPI_Code"]], week)
        if r["KPI_Code"] == "TK01":
            r["Evidence_Reference"] = f"EV-{r['Contract_No'][-3:]}-01"
    spec["evidence"] = ev
    spec["evidence_slots"] = max(spec["evidence_slots"], len(ev))
    return spec
