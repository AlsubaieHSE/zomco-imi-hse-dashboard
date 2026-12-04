"""Submission register (existing Power Query contract) and evidence register.

Submission_Register.csv keeps the exact V2.4.1 schema and grain (Consultant_ID x Contract_No x Reporting_Year x Week_No).
Additive audit columns are appended after the 12 contract columns; the model selects its 12 columns by name and
ignores the rest (Table.SelectColumns ... MissingField.UseNull).

Four different denominators are kept apart:
  * workbook-level receipt     - one returned workbook per consultant and week (Workbook_Summary.csv);
  * project-level coverage     - one register row per consultant x project (the model's 'Expected/Received Submissions');
  * KPI-level completeness     - Required_Inputs / Completed_Inputs (approved consultant-route KPIs only);
  * evidence-level completeness - Evidence_Required / Evidence_Referenced (references, never 'verified').
Nothing is invented: no submission timestamp unless P&TS supplies a receipt log, no 'late' without an approved cut-off.
"""
import datetime as dt

from . import sources, textio
from .workbook import NO_CUTOFF

AUDIT_COLUMNS = ["Register_Record_Type", "Workbook_SHA256", "Routing_Pending_Rows", "Evidence_Requirement_Pending_Rows",
                 "Values_Entered", "KPI_Rows", "Validation_Issues", "Cutoff_Status", "Generator_Version"]
EVIDENCE_COLUMNS = ["Evidence_ID", "Consultant_ID", "Contract_No", "KPI_Code", "Reporting_Year", "Week_No", "Reporting_Week",
                    "Evidence_Type", "Evidence_Reference", "Evidence_Date", "Evidence_Status", "Verification_Status", "Verified_By",
                    "Verified_Date", "Record_Type", "Remarks", "Workbook_File", "Workbook_SHA256"]
WORKBOOK_SUMMARY_COLUMNS = ["Consultant_ID", "Consultant_Name", "Reporting_Year", "Week_No", "Workbook_File", "Workbook_Received",
                            "Received_DateTime", "Projects", "KPI_Rows", "Values_Entered", "Required_Inputs", "Completed_Inputs",
                            "Evidence_Required", "Evidence_Referenced", "Validation_Checks_Failing", "Submission_Readiness",
                            "Cutoff_Status", "Register_Record_Type", "Workbook_SHA256"]


def _n(v):
    return "" if v is None or v == "" else str(int(v))


def cutoff_status(deadline, submitted):
    if deadline in (None, ""):
        return NO_CUTOFF
    if submitted in (None, ""):
        return "Cut-off defined - no receipt timestamp captured"
    return "Late" if submitted > deadline else "On time"


def load_receipt_log(path):
    """Optional P&TS receipt log: Consultant_ID, Workbook_File, Received_DateTime (ISO 'yyyy-mm-dd hh:mm')."""
    if not path:
        return {}
    header, rows, _ = textio.read_csv_dicts(path)
    out = {}
    for r in rows:
        ts = (r.get("Received_DateTime") or "").strip()
        try:
            t = dt.datetime.fromisoformat(ts) if ts else None
        except ValueError:
            t = None
        out[((r.get("Consultant_ID") or "").strip(), (r.get("Workbook_File") or "").strip())] = t
    return out


def build(readbacks, contract, week, record_type, receipt_log=None, expected=None, generator_version=""):
    """readbacks: list of (report, data, sha256) for consolidated workbooks.
    expected: optional {Consultant_ID: [Contract_No]} - assignments expected for the week; contracts without a
    returned workbook get Workbook_Received = N. Returns (register header, rows, workbook summary rows, evidence rows)."""
    cols = [c["name"] for c in contract["submission_register"]["columns"]]
    header = cols + AUDIT_COLUMNS
    year, weekno = week["Week_Key"] // 100, week["Week_Key"] % 100
    deadline = week.get("Submission_Deadline")
    reg, summary, evid = [], [], []
    received = set()
    receipt_log = receipt_log or {}
    for rep, data, sha in readbacks:
        ctl = rep["control"]
        cid = ctl["Consultant_ID"]
        received.add(cid)
        wfile = ctl["Workbook_File"]
        ts = receipt_log.get((cid, wfile)) if record_type == "Consolidated returned workbook" else None
        status = cutoff_status(deadline, ts)
        inputs = data["inputs"]
        for p in rep["portfolio"]:
            c = p["Contract_No"]
            mine = [r for r in inputs if r["Contract_No"] == c]
            routing_pending = sum(1 for r in mine if str(r.get("Input_Route") or "").casefold() == "pending classification")
            ev_pending = sum(1 for r in mine if str(r.get("Evidence_Required") or "").casefold() == "pending")
            row = {
                "Consultant_ID": cid, "Contract_No": c, "Reporting_Year": str(year), "Week_No": str(weekno),
                "Workbook_Received": "Y" if record_type == "Consolidated returned workbook" else "",
                "Required_Inputs": "" if routing_pending else _n(p["Required_Inputs"]),
                "Completed_Inputs": "" if routing_pending else _n(p["Completed_Inputs"]),
                "Evidence_Required": "" if ev_pending else _n(p["Evidence_Required"]),
                "Evidence_Referenced": "" if ev_pending else _n(p["Evidence_Referenced"]),
                "Local_Validation_Status": p["Validation_Status"] if record_type == "Consolidated returned workbook" else "Reconstructed - not a submission",
                "Submitted_DateTime": ts.strftime("%Y-%m-%d %H:%M") if ts else "",
                "Workbook_File": wfile,
                "Register_Record_Type": record_type, "Workbook_SHA256": sha, "Routing_Pending_Rows": str(routing_pending),
                "Evidence_Requirement_Pending_Rows": str(ev_pending), "Values_Entered": _n(p["Values_Entered"]),
                "KPI_Rows": _n(p["KPI_Rows"]), "Validation_Issues": _n(p["Validation_Issues"]), "Cutoff_Status": status,
                "Generator_Version": generator_version,
            }
            reg.append([row[h] for h in header])
        ov = rep["overview"]
        summary.append([cid, ctl.get("Consultant_Name") or "", str(year), str(weekno), wfile,
                        "Y" if record_type == "Consolidated returned workbook" else "",
                        ts.strftime("%Y-%m-%d %H:%M") if ts else "", str(ov["Assigned"]), str(ov["KPI_Rows"]), str(ov["Entered"]),
                        "" if ov["Required"] == 0 else str(ov["Required"]), "" if ov["Required"] == 0 else str(ov["Completed"]),
                        "" if ov["Ev_Required"] == 0 else str(ov["Ev_Required"]), "" if ov["Ev_Required"] == 0 else str(ov["Ev_Referenced"]),
                        str(ov["Failing"]), ov["Readiness"], status, record_type, sha])
        for e in rep["evidence"]:
            d = e.get("Evidence_Date")
            evid.append([e["Evidence_ID"], cid, e.get("Contract_No") or "", e.get("KPI_Code") or "", str(year), str(weekno),
                         e.get("Reporting_Week") or "", e.get("Evidence_Type") or "", e.get("Evidence_Reference") or "",
                         d.date().isoformat() if isinstance(d, dt.datetime) else (d or ""), e.get("Evidence_Status") or "",
                         e.get("Verification_Status") or "", "", "", e.get("Record_Type") or "", e.get("Remarks") or "", wfile, sha])
    for cid, contracts in sorted((expected or {}).items()):
        if cid in received:
            continue
        for c in sorted(contracts):
            row = {h: "" for h in header}
            row.update({"Consultant_ID": cid, "Contract_No": c, "Reporting_Year": str(year), "Week_No": str(weekno),
                        "Workbook_Received": "N", "Local_Validation_Status": "Not received",
                        "Register_Record_Type": "Expected - no returned workbook at consolidation", "Cutoff_Status": cutoff_status(deadline, None),
                        "Generator_Version": generator_version})
            reg.append([row[h] for h in header])
        summary.append([cid, "", str(year), str(weekno), "", "N", "", str(len(contracts)), "", "", "", "", "", "", "", "Not received",
                        cutoff_status(deadline, None), "Expected - no returned workbook at consolidation", ""])
    reg.sort(key=lambda r: (r[0], r[1]))
    return header, reg, summary, evid


def check_register(header, rows, contract):
    """Compatibility of a Submission_Register.csv with the Power Query contract (the checks the model relies on)."""
    cols = [c["name"] for c in contract["submission_register"]["columns"]]
    types = {c["name"]: c["type"] for c in contract["submission_register"]["columns"]}
    issues = []
    missing = [c for c in cols if c not in header]
    if missing:
        issues.append("missing columns: " + ", ".join(missing))
    idx = {h: i for i, h in enumerate(header)}
    seen = {}
    allowed = set(contract["submission_register"]["received_values"]["Y"] + contract["submission_register"]["received_values"]["N"])
    for n, r in enumerate(rows, start=2):
        if missing:
            break
        key = tuple(r[idx[c]].strip() for c in ("Consultant_ID", "Contract_No", "Reporting_Year", "Week_No"))
        if key in seen:
            issues.append(f"duplicate grain {key} (rows {seen[key]} and {n})")
        seen[key] = n
        for c in cols:
            v = r[idx[c]]
            if v == "":
                continue
            if types[c] == "int" and not isinstance(sources.m_int(v), int):
                issues.append(f"row {n} {c}: '{v}' is not an integer")
            if types[c] == "datetime":
                try:
                    dt.datetime.fromisoformat(v)
                except ValueError:
                    issues.append(f"row {n} {c}: '{v}' is not an ISO date-time")
        rv = r[idx["Workbook_Received"]].strip().upper()
        if rv and rv not in allowed:
            issues.append(f"row {n} Workbook_Received '{r[idx['Workbook_Received']]}' is not a recognised value (it would load as unknown)")
    return issues


def check_evidence(header, rows):
    issues = []
    if header != EVIDENCE_COLUMNS:
        issues.append("evidence register header differs from the schema")
        return issues
    idx = {h: i for i, h in enumerate(header)}
    seen = set()
    for n, r in enumerate(rows, start=2):
        key = (r[idx["Consultant_ID"]], r[idx["Evidence_ID"]].casefold(), r[idx["Reporting_Year"]], r[idx["Week_No"]])
        if key in seen:
            issues.append(f"row {n}: duplicate Evidence_ID {r[idx['Evidence_ID']]} for the consultant and week")
        seen.add(key)
        if r[idx["Verification_Status"]].lower().startswith("verified") and not r[idx["Verified_By"]]:
            issues.append(f"row {n}: marked verified without a P&TS verifier")
        rt = r[idx["Record_Type"]]
        if rt not in ("Consultant entry", "SYNTHETIC - illustrative only"):
            issues.append(f"row {n}: unknown Record_Type '{rt}'")
    return issues
