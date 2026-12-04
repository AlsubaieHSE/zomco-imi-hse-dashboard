"""KPI reference and input routing.

Nothing here invents a KPI definition, target, unit or route. Every attribute shown in a workbook is copied
from the KPI master ('01 KPI Master'), the KPI direction change log ('Change Log') or an approved routing
table supplied by P&TS (master/kpi_input_routing.csv). Where none of these states a route, the route is
"Pending classification" and the KPI is NOT counted as a required consultant input.
"""
import os

from . import sources, textio

ROUTES = {
    "CONSULTANT": "Consultant-entered",
    "CENTRAL": "Central source",
    "CALCULATED": "Calculated",
    "NOT_APPLICABLE": "Not applicable",
    "EXTERNAL": "External system",
    "PENDING": "Pending classification",
}
ROUTE_ALIASES = {
    "consultant": "CONSULTANT", "consultant-entered": "CONSULTANT", "consultant entered": "CONSULTANT", "consultant route": "CONSULTANT",
    "central": "CENTRAL", "central source": "CENTRAL", "central hsse": "CENTRAL",
    "calculated": "CALCULATED", "calculation": "CALCULATED", "derived": "CALCULATED",
    "n/a": "NOT_APPLICABLE", "na": "NOT_APPLICABLE", "not applicable": "NOT_APPLICABLE",
    "external": "EXTERNAL", "external system": "EXTERNAL",
    "pending": "PENDING", "pending classification": "PENDING",
}
ROUTING_FILE = "kpi_input_routing.csv"
ROUTING_COLUMNS = ["KPI_Code", "Input_Route", "Source_Owner", "Applies_To_Operation_Area", "Applies_To_Department",
                   "Evidence_Required", "Mandatory_Framework", "Approval_Status", "Approval_Reference", "Notes"]
APPROVED = "approved"
# A route recovered from the original V2 demonstration workbooks: it was the routing in force when the W39 package was
# filled in, but it was never formally approved. It is accepted as a distinct state - never relabelled "Approved".
RECOVERED = "recovered v2 - in force for w39"
RECOVERED_SOURCE = "Recovered V2 route - in force for the W39 package; formal P&TS approval pending"


def normalise_route(text):
    if text is None:
        return None
    return ROUTE_ALIASES.get(str(text).strip().lower())


def _yes(v):
    return str(v or "").strip().upper() in ("Y", "YES", "TRUE", "1", "REQUIRED")


def _scope_match(rule, code):
    """'' / ALL / * applies everywhere; otherwise a ';'-separated list of codes (case-insensitive)."""
    r = str(rule or "").strip()
    if r == "" or r.upper() in ("ALL", "*"):
        return True
    return str(code or "").strip().upper() in {x.strip().upper() for x in r.split(";") if x.strip()}


class KpiCatalogue:
    """Union of the KPI master, the governance log and the approved routing table."""

    def __init__(self, kpi_rows, kpi_report, governance, gov_report, routing_rows, routing_report):
        self.master_report, self.gov_report, self.routing_report = kpi_report, gov_report, routing_report
        self.order = []
        self.kpis = {}
        for r in kpi_rows:
            code = r["KPI_Code"]
            if code in self.kpis:
                continue
            self.order.append(code)
            g = governance.get(code, {})
            self.kpis[code] = {
                "KPI_Code": code,
                "Source_ID": r.get("Source_ID"),
                "Data_Sheet_KPI_Name": sources._s(r.get("Data_Sheet_KPI_Name")),
                "Definition_Sheet_KPI_Name": sources._s(r.get("Definition_Sheet_KPI_Name")),
                "Description": sources._s(r.get("Description")),
                "KPI_Domain": sources._s(r.get("KPI_Domain")),
                "Indicator_Nature": sources._s(r.get("Indicator_Nature")),
                "Business_Line": sources._s(r.get("Business_Line")),
                "Operating_Area": sources._s(r.get("Operating_Area")),
                "Department": sources._s(r.get("Department")),
                "Mapping_Status": sources._s(r.get("Mapping_Status")),
                "Frequency": sources._s(r.get("Frequency")),
                "Calculation_Method": sources._s(r.get("Calculation_Method")),
                "Proposed_Unit_Review": sources._s(r.get("Proposed_Unit_Review")),
                "Performance_Direction": sources._s(r.get("Performance_Direction")),
                "Target": r.get("Target") if not isinstance(r.get("Target"), tuple) else None,
                "RAG_Thresholds": sources._s(r.get("RAG_Thresholds")),
                "Data_Owner": sources._s(r.get("Data_Owner")),
                "Source_System": sources._s(r.get("Source_System")),
                "Evidence_Requirement": sources._s(r.get("Evidence_Requirement")),
                "Data_Readiness_Score": r.get("Data_Readiness_Score"),
                "Readiness_Status": sources._s(r.get("Readiness_Status")),
                "Issue_Note": sources._s(r.get("Issue_Note")),
                "Is_Rated": g.get("Is_Rated", "N" if governance else None),
                "Performance_Direction_Approved": g.get("Performance_Direction_Approved"),
                "Route": None, "Route_Source": None, "Source_Owner": None, "Applies_Area": "", "Applies_Department": "",
                "Evidence_Required": None, "Mandatory_Framework": None, "Approval_Reference": None,
            }
        self.routing_unknown_codes = []
        self.routing_rejected = []
        approved = {}
        for r in routing_rows or []:
            code = (r.get("KPI_Code") or "").strip()
            if code not in self.kpis:
                self.routing_unknown_codes.append(code)
                continue
            route = normalise_route(r.get("Input_Route"))
            if route is None:
                self.routing_rejected.append((code, f"unknown Input_Route '{r.get('Input_Route')}'"))
                continue
            if (r.get("Approval_Status") or "").strip().lower() not in (APPROVED, RECOVERED):
                self.routing_rejected.append((code, "Approval_Status is not 'Approved' (or 'Recovered V2 - in force for W39') - row ignored"))
                continue
            if code in approved:
                self.routing_rejected.append((code, "duplicate routing row - first kept"))
                continue
            approved[code] = r
        for code, k in self.kpis.items():
            r = approved.get(code)
            if r is not None:
                recovered = (r.get("Approval_Status") or "").strip().lower() == RECOVERED
                k.update(Route=normalise_route(r.get("Input_Route")),
                         Route_Source=RECOVERED_SOURCE if recovered else "Approved routing table (kpi_input_routing.csv)",
                         Source_Owner=(r.get("Source_Owner") or "").strip() or k["Data_Owner"],
                         Applies_Area=(r.get("Applies_To_Operation_Area") or "").strip(),
                         Applies_Department=(r.get("Applies_To_Department") or "").strip(),
                         Evidence_Required=None if str(r.get("Evidence_Required") or "").strip().upper() == "PENDING"
                         else _yes(r.get("Evidence_Required")),
                         Mandatory_Framework=_yes(r.get("Mandatory_Framework")),
                         Approval_Reference=(r.get("Approval_Reference") or "").strip() or None)
            else:
                k.update(Route="PENDING", Route_Source="No approved route - pending P&TS classification",
                         Source_Owner=k["Data_Owner"], Evidence_Required=None, Mandatory_Framework=None)

    # ------------------------------------------------------------------ queries
    @property
    def available(self):
        return bool(self.kpis)

    @property
    def routing_approved(self):
        return any(k["Route_Source"].startswith(("Approved", "Recovered")) for k in self.kpis.values())

    def get(self, code):
        return self.kpis.get((code or "").strip())

    def name(self, code, fallback=None):
        """Display name: the name carried by the source record, else the KPI master's data-sheet name."""
        if fallback:
            return fallback
        k = self.get(code)
        if not k:
            return None
        return k["Data_Sheet_KPI_Name"] or k["Definition_Sheet_KPI_Name"]

    def route_for(self, code, area, department):
        """Route of one KPI for one project. Returns (route key, label, applicability label)."""
        k = self.get(code)
        if k is None:
            return None, "Unknown KPI code", "Unknown KPI code"
        if k["Route"] == "PENDING":
            return "PENDING", ROUTES["PENDING"], "Pending classification"
        if not (_scope_match(k["Applies_Area"], area) and _scope_match(k["Applies_Department"], department)):
            return "NOT_APPLICABLE", ROUTES["NOT_APPLICABLE"], "Not applicable to this project (approved scope)"
        if k["Route"] == "NOT_APPLICABLE":
            return "NOT_APPLICABLE", ROUTES["NOT_APPLICABLE"], "Not applicable (approved)"
        return k["Route"], ROUTES[k["Route"]], "Applicable"

    def is_required_input(self, code, area, department):
        route, _, _ = self.route_for(code, area, department)
        return route == "CONSULTANT"

    def evidence_required(self, code, area, department):
        k = self.get(code)
        return bool(k and self.is_required_input(code, area, department) and k["Evidence_Required"])

    def summary(self):
        counts = {}
        for k in self.kpis.values():
            counts[k["Route"]] = counts.get(k["Route"], 0) + 1
        return {"kpis": len(self.kpis), "routes": {ROUTES[r]: n for r, n in sorted(counts.items())},
                "routing_table": self.routing_report, "routing_unknown_codes": self.routing_unknown_codes,
                "routing_rejected": self.routing_rejected,
                "mandatory_framework_flagged": sum(1 for k in self.kpis.values() if k["Mandatory_Framework"])}


def load(data_root, contract, routing_path=None):
    kpi_rows, kpi_rep = sources.read_kpi_master(data_root, contract)
    gov, gov_rep = sources.read_governance(data_root, contract)
    if routing_path is None:
        routing_path = sources.find_ci(sources.resolve(data_root, "master"), ROUTING_FILE) if data_root else None
    rrows, rrep = None, {"file": "master/" + ROUTING_FILE, "status": "MISSING", "detail": "optional - no approved routing supplied"}
    if routing_path and os.path.isfile(routing_path):
        header, rrows, info = textio.read_csv_dicts(routing_path)
        missing = [c for c in ("KPI_Code", "Input_Route", "Approval_Status") if c not in header]
        if missing:
            rrep = {"file": "master/" + ROUTING_FILE, "status": "SCHEMA_ERROR", "detail": "missing columns: " + ", ".join(missing)}
            rrows = None
        else:
            rrep = {"file": "master/" + ROUTING_FILE, "status": "OK", "detail": f"{len(rrows)} row(s)", "sha256": info["sha256"]}
    return KpiCatalogue(kpi_rows, kpi_rep, gov, gov_rep, rrows, rrep)


def routing_draft_rows(cat):
    """A DRAFT routing table for P&TS review. Every row is 'Pending' - the generator never approves a route.
    The Source_Owner / Evidence columns echo the KPI master so the reviewer starts from the source facts."""
    rows = []
    for code in cat.order:
        k = cat.kpis[code]
        rows.append([code, "Pending classification", k["Data_Owner"] or "", "ALL", "ALL",
                     "", "", "Draft - not approved", "",
                     "KPI master: Source_System=%s; Evidence_Requirement=%s; Indicator_Nature=%s" % (
                         k["Source_System"] or "-", k["Evidence_Requirement"] or "-", k["Indicator_Nature"] or "-")])
    return ROUTING_COLUMNS, rows
