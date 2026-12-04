"""Assemble one workbook specification per consultant from the governed sources.

Row set (grain) of a workbook for week W and consultant C:
  * W exists in the history  -> exactly the history rows of week W whose Consultant_ID is C (the source grain:
    one row per Contract_No x KPI_Code). Values, targets, corrective-action fields and the derived fields are carried
    from the source record; nothing is added, dropped or re-valued.
  * W is a new week         -> the contracts assigned to C in the frozen project master, each with the KPI set it had
    in the structure week (default: the latest earlier week). Values are blank - the consultant enters them.
Assignments always come from the data / frozen master, never from a guess.
"""
import datetime as dt
import re

from . import entities, excelcalc as xc, history as H, kpis as K, sources

CLOSURE_VOCABULARY = ["Open", "In Progress", "Pending Verification", "Closed"]       # DimActionStatus (model)
EVIDENCE_TYPES = ["Inspection record", "Permit / certificate", "Training record", "Audit / assessment report",
                  "Incident / investigation report", "Photo / site record", "Meeting minutes", "Other (describe in Remarks)"]
EVIDENCE_STATUSES = ["Referenced", "Available on request", "Not available"]
FALSY = {"N", "NO", "FALSE", "0"}


def safe_file_part(s):
    s = re.sub(r"[\\/:*?\"<>|]+", "", str(s)).strip()
    return re.sub(r"\s+", "_", s)


def workbook_file_name(consultant_id, consultant_name, week_no):
    return f"{safe_file_part(consultant_id)}_{safe_file_part(consultant_name)}_W{int(week_no):02d}.xlsx"


def provenance(flags, test_fixture=False):
    if test_fixture:
        return "TEST", "TEST FIXTURE - synthetic values generated only to self-test the reporting package - NOT operational data"
    vals = sorted({f for f in flags if f not in (None, "")})
    if not vals:
        return "", "Data provenance not declared (Demo_Flag blank) - treat every value as unverified"
    flag = vals[0] if len(vals) == 1 else ";".join(vals)
    if all(v.strip().upper() in FALSY for v in vals):
        return flag, f"Provenance declared by the source: Demo_Flag = {flag}"
    return flag, f"DEMO / SYNTHETIC SOURCE (Demo_Flag = {flag}) - illustrative values, not verified performance"


def _num(v):
    n = sources.m_number(v)
    if isinstance(n, tuple):
        return v            # unparsable source text is preserved as text and flagged 'Invalid value'
    if n is None:
        return None
    return int(n) if n == int(n) and abs(n) < 1e15 else n


def _int(v):
    n = sources.m_int(v)
    return v if isinstance(n, tuple) else n


def _due(v):
    d, pattern = sources.parse_date_text(v)
    if d is None:
        return None
    if isinstance(d, tuple):
        return v            # ambiguous / unparsable text is preserved verbatim (exported unchanged, flagged)
    return d


def _blank_none(v):
    return None if v in (None, "") else v


class Context:
    """Everything the generator needs, loaded once."""

    def __init__(self, data_root, contract, master_folder=None, routing_path=None, test_fixture=False):
        self.data_root = data_root
        self.contract = contract
        self.test_fixture = test_fixture
        self.master_folder = master_folder or sources.resolve(data_root, "master")
        self.master = entities.Master(self.master_folder, contract)
        self.kpi = K.load(data_root, contract, routing_path)
        self.calendar, self.calendar_report = sources.read_calendar(data_root, contract)
        self.history = H.History(data_root, contract)
        self.method = H.verify_method(self.history.all_rows(), self.kpi)
        self.projects = entities.bind_projects(self.history.all_rows(), self.master) if self.history.available else {}
        self.kpi_order = {c: i for i, c in enumerate(self.kpi.order)}

    # ------------------------------------------------------------------ helpers
    def week(self, week_key):
        return next((w for w in self.calendar if w["Week_Key"] == week_key), None)

    def current_assignment(self, before=None):
        """Contract -> (latest week in which the contract appears, sorted consultant IDs reporting it in that week).
        before: only weeks strictly earlier than this week key. More than one ID = ambiguous (never resolved here)."""
        latest = {}
        for r in self.history.all_rows():
            c = H._t(r.get("Contract_No")).strip()
            wk = H.week_key_of(r)
            cid = H._t(r.get("Consultant_ID")).strip()
            if not c or wk is None or not cid or (before is not None and wk >= before):
                continue
            cur = latest.get(c)
            if cur is None or wk > cur[0]:
                latest[c] = (wk, {cid})
            elif wk == cur[0]:
                cur[1].add(cid)
        return {c: (wk, sorted(ids)) for c, (wk, ids) in latest.items()}

    def fingerprints(self, extra=None):
        fp = dict(self.master.fingerprint())
        for key in ("kpi_master", "governance"):
            p = sources.resolve(self.data_root, self.contract[key]["file"]) if self.data_root else None
            fp[self.contract[key]["file"].replace("\\", "/")] = sources.textio.sha256_file(p) if p else None
        fp.update(extra or {})
        return fp

    # ------------------------------------------------------------------ the workbook spec
    def kpi_reference(self):
        out = []
        for code in self.kpi.order:
            k = self.kpi.kpis[code]
            out.append({
                "KPI_Code": code, "Source_ID": k["Source_ID"], "KPI_Name": k["Data_Sheet_KPI_Name"] or k["Definition_Sheet_KPI_Name"],
                "KPI_Domain": k["KPI_Domain"], "Description": k["Description"], "Indicator_Nature": k["Indicator_Nature"],
                "Calculation_Method": k["Calculation_Method"], "Unit_Proposed_Review": k["Proposed_Unit_Review"],
                "Performance_Direction": k["Performance_Direction"], "Approved_Direction": k["Performance_Direction_Approved"],
                "Target": k["Target"], "RAG_Thresholds": k["RAG_Thresholds"], "Is_Rated": k["Is_Rated"], "Frequency": k["Frequency"],
                "Source_Owner": k["Source_Owner"], "Source_System": k["Source_System"], "Evidence_Requirement": k["Evidence_Requirement"],
                "Input_Route": K.ROUTES[k["Route"]], "Route_Source": k["Route_Source"], "Approval_Reference": k["Approval_Reference"],
                "Readiness_Status": k["Readiness_Status"], "Mapping_Status": k["Mapping_Status"],
            })
        return out

    def closure_list(self):
        seen = list(CLOSURE_VOCABULARY)
        for r in self.history.all_rows():
            v = H._t(r.get("Closure_Status"))
            if v and v not in seen:
                seen.append(v)
        return seen

    def project_record(self, contract_no, consultant_id, export_name_mode):
        p = self.projects.get(contract_no)
        if p is None:
            return None
        governed = export_name_mode == "governed"
        exp_project = (p["Project_Name_Governed"] if (governed and p["Project_Name_Governed"]) else p["Project_Name_Source"]) or ""
        mapped = p["Contractor_ID"] is not None and p.get("Contractor_Full_Name") is not None
        exp_contractor = (p["Contractor_Name"] if (governed and mapped) else p["Contractor_Name_Source"]) or ""
        return {
            "Contract_No": contract_no, "Project_Name": p["Project_Name"], "Project_Short_Name": p["Project_Short_Name"],
            "Operation_Area_Code": p["Operating_Area"] or "", "Operation_Area": p["Operation_Area_Name"] or "",
            "Department_Code": p["Department_Code"] or "", "Department": p["Department"] or "",
            "Contractor_ID": p["Contractor_ID"] or "", "Contractor": p["Contractor_Name"] or "",
            "Site_Location": p["Site_Location"] or "", "Project_Type": p["Project_Type"] or "", "Voltage_Level": p["Voltage_Level"] or "",
            "Project_Status": p["Project_Status_Display"], "Consultant_ID": consultant_id,
            "Project_Verification_Status": p["Project_Verification_Status"],
            "Export_Project_Name": exp_project, "Export_Contractor_Name": exp_contractor,
            "_binding": p,
        }

    def consultant_rows(self, week_key, consultant_id, structure_week=None, assignment=None):
        """Return (rows, mode, notes) for one consultant."""
        notes = []
        src = [r for r in self.history.week_rows(week_key) if H._t(r.get("Consultant_ID")).strip() == consultant_id]
        if src:
            mode = "source"
            base = src
        else:
            mode = "new_week"
            ref_week = structure_week
            if ref_week is None:
                earlier = [w for w in self.history.weeks() if w < week_key]
                ref_week = earlier[-1] if earlier else None
            if ref_week is None:
                return [], mode, ["no history week to take the KPI structure from"]
            assign = assignment or {}
            mine = sorted(c for c, cid in assign.items() if cid == consultant_id)
            ref_rows = [r for r in self.history.week_rows(ref_week) if H._t(r.get("Contract_No")).strip() in mine]
            seen, base = set(), []
            for r in ref_rows:
                k = (H._t(r.get("Contract_No")).strip(), H._t(r.get("KPI_Code")).strip())
                if k in seen:
                    continue
                seen.add(k)
                base.append(r)
            missing = [c for c in mine if c not in {k[0] for k in seen}]
            if missing:
                notes.append(f"{len(missing)} assigned contract(s) have no rows in structure week {ref_week}: {', '.join(missing[:10])}")
        rows = []
        for r in base:
            contract = H._t(r.get("Contract_No"))
            code = H._t(r.get("KPI_Code")).strip()
            p = self.projects.get(contract) or {}
            route, route_label, applic = self.kpi.route_for(code, p.get("Operating_Area"), p.get("Department_Code"))
            k = self.kpi.get(code) or {}
            if route == "PENDING" or route is None:
                ev_req = "Pending"
            elif (k.get("Evidence_Required") is None and k.get("Route_Source")
                  and self.kpi.is_required_input(code, p.get("Operating_Area"), p.get("Department_Code"))):
                ev_req = "Pending"          # routed, but the evidence requirement itself is not decided
            else:
                ev_req = "Y" if self.kpi.evidence_required(code, p.get("Operating_Area"), p.get("Department_Code")) else "N"
            loaded = None
            if mode == "source":
                loaded = {"KPI_Value": _num(r.get("KPI_Value")), "Target": _num(r.get("Target")),
                          "Achievement_Pct": _num(r.get("Achievement_Pct")), "Status_Key": _int(r.get("Status_Key")),
                          "RAG_Status": _blank_none(r.get("RAG_Status")), "Record_Key": _blank_none(r.get("Record_Key")),
                          "Source_File": _blank_none(r.get("Source_File")), "Week_Label": _blank_none(r.get("Week_Label"))}
            rows.append({
                "Row_ID": f"{contract}|{code}", "Contract_No": contract, "KPI_Code": code,
                "KPI_Name": _blank_none(r.get("KPI_Name")) or self.kpi.name(code),
                "Actual_Value": loaded["KPI_Value"] if loaded else None,
                "Target_Value": loaded["Target"] if loaded else (_num(r.get("Target")) if _num(r.get("Target")) is not None else k.get("Target")),
                "Unit_Proposed": k.get("Proposed_Unit_Review"), "Direction": k.get("Performance_Direction"),
                "Input_Route": route_label, "Applicability": applic, "Evidence_Required": ev_req, "Evidence_Reference": None,
                "Deficiency": _blank_none(r.get("Deficiency")) if loaded else None,
                "Corrective_Action": _blank_none(r.get("Corrective_Action")) if loaded else None,
                "Action_Owner": _blank_none(r.get("Action_Owner")) if loaded else None,
                "Due_Date": _due(r.get("Due_Date")) if loaded else None,
                "Closure_Status": _blank_none(r.get("Closure_Status")) if loaded else None,
                "Remarks": None, "KPI_Domain": k.get("KPI_Domain"), "KPI_Definition": k.get("Description"),
                "Source_ID": _int(r.get("Source_ID")) if _blank_none(r.get("Source_ID")) is not None else k.get("Source_ID"),
                "loaded": loaded,
                "Performance_Profile": _blank_none(r.get("Performance_Profile")),
                "Demo_Flag": _blank_none(r.get("Demo_Flag")) if loaded else None,
                "_route": route,
            })
        rows.sort(key=lambda x: (x["Contract_No"], self.kpi_order.get(x["KPI_Code"], 10 ** 6), x["KPI_Code"]))
        return rows, mode, notes

    def spec(self, week_key, consultant_id, export_name_mode="governed", structure_week=None, assignment=None,
             evidence_rows=None, evidence_slots_per_project=10, provenance_flag=None):
        cons = self.master.consultant(consultant_id) or {}
        wk = self.week(week_key) or {}
        rows, mode, notes = self.consultant_rows(week_key, consultant_id, structure_week, assignment)
        contracts = sorted({r["Contract_No"] for r in rows})
        projects = []
        for c in contracts:
            rec = self.project_record(c, consultant_id, export_name_mode)
            if rec is None:
                notes.append(f"contract {c} has no binding")
                continue
            projects.append(rec)
        if mode == "source":
            flag, text = provenance([r["Demo_Flag"] for r in rows], self.test_fixture)
        else:
            flag = provenance_flag or ("TEST" if self.test_fixture else "")
            _, text = provenance([flag], self.test_fixture)
        src_labels = sorted({H._t(r.get("Consultant_Name")) for r in self.history.all_rows()
                             if H._t(r.get("Consultant_ID")).strip() == consultant_id and H._t(r.get("Consultant_Name"))})
        export_consultant = (cons.get("Consultant_Name") if export_name_mode == "governed" and cons.get("Consultant_Name")
                             else (src_labels[0] if src_labels else cons.get("Consultant_Name", "")))
        name = cons.get("Consultant_Name") or (src_labels[0] if src_labels else consultant_id)
        wfile = workbook_file_name(consultant_id, name, wk.get("Week_No", week_key % 100))
        export_cols = [c["name"] for c in self.contract["data_export"]["columns"]]
        if export_name_mode == "governed":
            export_cols += [c["name"] for c in self.contract["data_export"]["additive_columns"]]
        ev = list(evidence_rows or [])
        created = wk.get("Week_Start") or dt.datetime(2026, 1, 1)
        return {
            "title_suffix": f"{consultant_id} W{int(wk.get('Week_No', week_key % 100)):02d}",
            "template": False, "test_fixture": self.test_fixture,
            "consultant": {"Consultant_ID": consultant_id, "Consultant_Name": name,
                           "Consultant_Short_Name": cons.get("Consultant_Short_Name"), "Consultant_Company": cons.get("Consultant_Company"),
                           "Identity_Verification_Status": cons.get("Identity_Verification_Status")},
            "week": {"Week_Key": week_key, **{k: wk.get(k) for k in ("Week_Label", "Week_Start", "Week_End", "Submission_Deadline")}},
            "issued_week_key": week_key, "calendar": self.calendar, "projects": projects, "rows": rows, "evidence": ev,
            "evidence_slots": max(len(ev), evidence_slots_per_project * max(len(projects), 1)),
            "kpi_ref": self.kpi_reference(),
            "lists": {"closure_status": self.closure_list(), "evidence_type": EVIDENCE_TYPES, "evidence_status": EVIDENCE_STATUSES},
            "method": self.method, "workbook_file": wfile, "provenance_flag": flag, "provenance_text": text,
            "export_columns": export_cols, "export_consultant_name": export_consultant, "export_name_mode": export_name_mode,
            "fingerprints": self.fingerprints(), "created": created if isinstance(created, dt.datetime) else dt.datetime(2026, 1, 1),
            "_mode": mode, "_notes": notes,
        }


def template_spec(contract, master=None, kpi_cat=None, calendar=None, method=None):
    """The reusable master template: complete structure, no consultant, no rows."""
    kref = []
    if kpi_cat is not None and kpi_cat.available:
        ctx = Context.__new__(Context)
        ctx.kpi = kpi_cat
        kref = Context.kpi_reference(ctx)
    export_cols = [c["name"] for c in contract["data_export"]["columns"]] + [c["name"] for c in contract["data_export"]["additive_columns"]]
    return {
        "title_suffix": "MASTER TEMPLATE", "template": True, "test_fixture": False, "consultant": None,
        "week": {"Week_Key": None}, "issued_week_key": None, "calendar": calendar or [], "projects": [], "rows": [], "evidence": [],
        "evidence_slots": 1, "kpi_ref": kref,
        "lists": {"closure_status": CLOSURE_VOCABULARY, "evidence_type": EVIDENCE_TYPES, "evidence_status": EVIDENCE_STATUSES},
        "method": method or xc.Method(), "workbook_file": "PDC_Consultant_Reporting_Workbook_TEMPLATE_V3.0.xlsx",
        "provenance_flag": "", "provenance_text": "MASTER TEMPLATE - structure only. Consultant workbooks are issued from it by the generator "
                                                  "(rows come from the frozen project master and the KPI master; no values are pre-filled).",
        "export_columns": export_cols, "export_consultant_name": "", "export_name_mode": "governed",
        "fingerprints": {}, "created": dt.datetime(2026, 1, 1), "_mode": "template", "_notes": [],
    }
