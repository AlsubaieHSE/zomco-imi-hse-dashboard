"""Governed entity master: loading, contractor identity, project binding and the append-only freeze.

The binding is an exact Python replica of the V2.4.1 Power Query logic (DimProject partition,
fnNormalizeContractors, fnNormalizeDepartments) so that freezing projects_master.csv changes no
displayed name. Text comparisons are ordinal (Power Query default); keys are trimmed + upper-cased
exactly where the M code does so.
"""
import os

from . import sources, textio

FROZEN_HEADER_V241 = ["Contract_No", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level",
                      "Operation_Area_Code", "Department_Code", "Consultant_ID", "Contractor_ID", "Project_Status", "Entity_Source_Type"]
# additive audit columns (the V2.4.1 reader selects its columns by name and ignores these)
FROZEN_AUDIT = ["Project_Name_Source", "All_Consultant_IDs", "Project_Binding_Method"]
MASTER_FILES = {
    "consultants": "consultants_master.csv", "contractors": "contractors_master.csv",
    "source_map": "contractor_source_map.csv", "departments": "departments_master.csv",
    "areas": "operation_areas_master.csv", "catalogue": "project_name_catalogue.csv",
    "projects": "projects_master.csv",
}
REQUIRED_MASTER = ("consultants", "contractors", "departments", "areas", "catalogue")


def _upper(v):
    return ("" if v is None else str(v)).strip().upper()


def _distinct(rows, keyf):
    seen, out = set(), []
    for r in rows:
        k = keyf(r)
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


class Master:
    def __init__(self, folder, contract):
        self.folder = folder
        self.files = {}
        ent = contract["entity_master"]

        def load(key, query):
            fn = MASTER_FILES[key]
            p = sources.find_ci(folder, fn) if folder else None
            cols = ent[query]["columns"]
            rows = sources.read_master_csv(p, cols)
            self.files[key] = {"file": fn, "present": rows is not None,
                               "sha256": textio.sha256_file(p) if p and os.path.isfile(p) else None,
                               "rows": 0 if rows is None else len(rows), "path": p}
            return rows or []

        cons = [r for r in load("consultants", "Entity_Consultants_Raw") if r["Consultant_ID"] is not None]
        self.consultants = {r["Consultant_ID"].upper(): r for r in _distinct(cons, lambda r: r["Consultant_ID"].upper())}
        ctr = [r for r in load("contractors", "Entity_Contractors_Raw") if r["Contractor_ID"] is not None]
        self.contractors = {r["Contractor_ID"].upper(): r for r in _distinct(ctr, lambda r: r["Contractor_ID"].upper())}
        smap = [r for r in load("source_map", "Entity_ContractorSourceMap_Raw")
                if r["Source_Contractor_Name"] is not None and r["Contractor_ID"] is not None]
        self.source_map = {r["Source_Contractor_Name"].upper(): r["Contractor_ID"]
                           for r in _distinct(smap, lambda r: r["Source_Contractor_Name"].upper())}
        deps = [r for r in load("departments", "Entity_Departments_Raw") if r["Department_Code"] is not None]
        self.departments = {r["Department_Code"].upper(): r for r in _distinct(deps, lambda r: r["Department_Code"].upper())}
        areas = [r for r in load("areas", "Entity_OperationAreas_Raw") if r["Operation_Area_Code"] is not None]
        self.areas = {r["Operation_Area_Code"].upper(): r for r in _distinct(areas, lambda r: r["Operation_Area_Code"].upper())}
        cat = []
        for r in load("catalogue", "Entity_ProjectCatalogue_Raw"):
            if None in (r["Operation_Area_Code"], r["Department_Code"], r["Slot"], r["Project_Name"]):
                continue
            try:
                slot = int(r["Slot"])
            except ValueError:
                continue
            r = dict(r, Slot=slot, Area_Key=r["Operation_Area_Code"].upper(), Dept_Key=r["Department_Code"].upper())
            cat.append(r)
        self.catalogue = _distinct(cat, lambda r: (r["Area_Key"], r["Dept_Key"], r["Slot"]))
        frozen = [r for r in load("projects", "Entity_Projects_Raw") if r["Contract_No"] is not None and r["Project_Name"] is not None]
        self.frozen = {r["Contract_No"]: r for r in _distinct(frozen, lambda r: r["Contract_No"])}
        # the frozen file exactly as on disk (all columns, original order) for append-only freezing
        p = self.files["projects"]["path"]
        if p and os.path.isfile(p):
            self.frozen_header, self.frozen_rows, _ = textio.read_csv_raw(p)
        else:
            self.frozen_header, self.frozen_rows = [], []

    def missing_required(self):
        return [MASTER_FILES[k] for k in REQUIRED_MASTER if not self.files[k]["present"]]

    def fingerprint(self):
        return {v["file"]: v["sha256"] for v in self.files.values()}

    # ------------------------------------------------------------------ names (V2.4.1 semantics)
    def consultant_name(self, consultant_id):
        r = self.consultants.get(_upper(consultant_id))
        return r["Consultant_Name"] if r else None

    def consultant(self, consultant_id):
        return self.consultants.get(_upper(consultant_id))

    def contractor_binding(self, name_source, source_id=None):
        """fnNormalizeContractors for one row. Returns dict(Contractor_ID, method, display, short, full, entity_type)."""
        key = _upper(name_source)
        if key == "":
            return {"Contractor_ID": None, "method": None, "display": None, "short": None, "full": None, "entity_type": None}
        last = key.split(" ")[-1]
        n = None
        if len(last) == 1 and "A" <= last <= "Z":
            n = ord(last) - 64
        else:
            try:
                n = float(last)
            except ValueError:
                n = None
        rule = None if (n is None or n < 1 or n > 99 or int(n) != n) else "CTR-%02d" % int(n)
        mapped = self.source_map.get(key)
        sid = None if source_id is None else str(source_id).strip()
        if sid:
            cid, method = sid, "Source Contractor_ID (preserved)"
        elif mapped is not None:
            cid, method = mapped, "contractor_source_map.csv"
        elif rule is not None:
            cid, method = rule, "Rule: exported suffix -> CTR-nn"
        else:
            cid, method = None, "UNMAPPED"
        m = self.contractors.get(_upper(cid)) if cid else None
        if m and m.get("Contractor_Display_Name"):
            display = m["Contractor_Display_Name"]
        elif cid is not None:
            display = f"{cid} - not in entity master"
        else:
            display = "Unmapped contractor - see Entity_Master_Review"
        short = (m or {}).get("Contractor_Short_Name") or display
        return {"Contractor_ID": cid, "method": method, "display": display, "short": short,
                "full": (m or {}).get("Contractor_Name"), "entity_type": (m or {}).get("Entity_Source_Type")}

    def department(self, code):
        if code is None:
            return None, None
        m = self.departments.get(_upper(code))
        label = (m or {}).get("Department_Name") or str(code)
        return label, (m or {}).get("Department_Short_Name") or label

    def area_name(self, code):
        if code is None:
            return None
        m = self.areas.get(_upper(code))
        return (m or {}).get("Operation_Area_Name") or code


# ----------------------------------------------------------------------------- DimProject replica
def _min(values):
    vals = [v for v in values if v is not None]
    return min(vals) if vals else None


def bind_projects(export_rows, master):
    """Replica of the V2.4.1 DimProject partition. export_rows: iterable of dicts (raw CSV text; a column absent
    from a file is None, exactly like Table.Combine). Returns {Contract_No: project dict}."""
    groups = {}
    for r in export_rows:
        c = r.get("Contract_No")
        if c is None or str(c).strip() == "":
            continue
        groups.setdefault(c, []).append(r)

    contracts = []
    for c, rows in groups.items():
        def col(name):
            return [x.get(name) for x in rows]
        rec = {
            "Contract_No": c,
            "Project_Name_Source": _min(col("Project_Name")),
            "Operating_Area": _min(col("Operating_Area")),
            "Department_Code": _min(col("Department")),
            "Contractor_Name_Source": _min(col("Contractor_Name")),
            "Source_Contractor_ID": _min(col("Contractor_ID")),
            "Primary_Consultant_ID": _min(col("Consultant_ID")),
            "All_Consultant_IDs": sorted({v for v in col("Consultant_ID") if v is not None}),
            "Attribute_Variant_Count": max(len({v for v in col(k) if v is not None})
                                           for k in ("Project_Name", "Operating_Area", "Department", "Contractor_Name")),
        }
        rec["Consultant_Assignment_Count"] = len(rec["All_Consultant_IDs"])
        rec["Contract_Key"] = str(c).strip()
        rec["Area_Key"] = _upper(rec["Operating_Area"])
        rec["Dept_Key"] = _upper(rec["Department_Code"])
        contracts.append(rec)

    frozen_names = [r["Project_Name"] for r in master.frozen.values() if r["Project_Name"] is not None]
    cat_depts = {r["Dept_Key"] for r in master.catalogue}
    bound = []
    open_rows = []
    for rec in contracts:
        fz = master.frozen.get(rec["Contract_Key"])
        if fz is not None:
            rec.update(Project_Name=fz["Project_Name"], Project_Short_Name=fz["Project_Short_Name"], Site_Location=fz["Site_Location"],
                       Project_Type=fz["Project_Type"], Voltage_Level=fz["Voltage_Level"], Project_Status=fz["Project_Status"],
                       Project_Entity_Source_Type=fz["Entity_Source_Type"], Project_Binding_Method="Frozen: projects_master.csv",
                       Is_Frozen=True, Slot=None, Group_Dept_Key=None)
            bound.append(rec)
        else:
            rec["Group_Dept_Key"] = rec["Dept_Key"] if rec["Dept_Key"] in cat_depts else "*"
            rec["Is_Frozen"] = False
            open_rows.append(rec)

    by_group = {}
    for rec in open_rows:
        by_group.setdefault((rec["Area_Key"], rec["Group_Dept_Key"]), []).append(rec)
    for g, rows in by_group.items():
        for i, rec in enumerate(sorted(rows, key=lambda x: x["Contract_Key"]), start=1):
            rec["Slot"] = i
    free = {}
    for r in master.catalogue:
        if r["Project_Name"] in frozen_names:
            continue
        free.setdefault((r["Area_Key"], r["Dept_Key"]), []).append(r)
    free_index = {}
    for g, rows in free.items():
        for i, r in enumerate(sorted(rows, key=lambda x: x["Slot"]), start=1):
            free_index[(g[0], g[1], i)] = r
    for rec in open_rows:
        cat = free_index.get((rec["Area_Key"], rec["Group_Dept_Key"], rec["Slot"]))
        if cat:
            rec.update(Project_Name=cat["Project_Name"], Project_Short_Name=cat["Project_Short_Name"], Site_Location=cat["Site_Location"],
                       Project_Type=cat["Project_Type"], Voltage_Level=cat["Voltage_Level"], Project_Entity_Source_Type=cat["Entity_Source_Type"],
                       Catalogue_Slot=cat["Slot"])
            rec["Project_Binding_Method"] = f"Catalogue: {rec['Area_Key']} / {rec['Group_Dept_Key']} slot {rec['Slot']}"
        else:
            rec.update(Project_Name=None, Project_Short_Name=None, Site_Location=None, Project_Type=None, Voltage_Level=None,
                       Project_Entity_Source_Type=None)
            rec["Project_Binding_Method"] = f"UNBOUND - no catalogue slot for {rec['Area_Key']} / {rec['Group_Dept_Key']}"
        rec["Project_Status"] = None
        bound.append(rec)

    out = {}
    for rec in bound:
        rec["Project_Name_Governed"] = rec["Project_Name"]
        name = rec["Project_Name"] if rec["Project_Name"] is not None else "Unbound project " + str(rec["Contract_No"])
        rec["Project_Name"] = name
        rec["Project_Short_Name"] = rec["Project_Short_Name"] if rec["Project_Short_Name"] is not None else name
        rec["Project_Status_Display"] = rec["Project_Status"] if rec["Project_Status"] is not None else "Not in source"
        cb = master.contractor_binding(rec["Contractor_Name_Source"], rec["Source_Contractor_ID"])
        rec.update(Contractor_ID=cb["Contractor_ID"], Contractor_Binding_Method=cb["method"], Contractor_Name=cb["display"],
                   Contractor_Short_Name=cb["short"], Contractor_Full_Name=cb["full"], Contractor_Entity_Source_Type=cb["entity_type"])
        dep, dep_short = master.department(rec["Department_Code"])
        rec["Department"], rec["Department_Short_Name"] = dep, dep_short
        rec["Operation_Area_Name"] = master.area_name(rec["Operating_Area"])
        rec["Project_Verification_Status"] = "Illustrative name (entity master) - not a verified contract"
        if rec["Contract_No"] not in out:          # Table.Distinct(Final, {"Contract_No"})
            out[rec["Contract_No"]] = rec
    return out


def sorted_projects(projects):
    return sorted(projects.values(), key=lambda p: (p["Operating_Area"] or "", p["Department_Code"] or "", p["Contract_Key"]))


# ----------------------------------------------------------------------------- append-only freeze
def freeze_rows(projects, master, current=None):
    """projects_master.csv content: every row already frozen is kept VERBATIM (append-only); every other contract is
    appended with the binding it has today, so no frozen name can ever shift when contracts are added later.
    current: optional {Contract_No: [Consultant_ID, ...]} - the consultant(s) of the contract's latest reporting week
    (informational column; the model takes the consultant from every fact row, never from this file)."""
    header = list(master.frozen_header) if master.frozen_header else FROZEN_HEADER_V241 + FROZEN_AUDIT
    for c in FROZEN_HEADER_V241 + FROZEN_AUDIT:
        if c not in header:
            header.append(c)
    kept = []
    existing = set()
    for raw in master.frozen_rows:
        row = dict(zip(master.frozen_header, raw))
        kept.append([row.get(c, "") for c in header])
        if (row.get("Contract_No") or "").strip():
            existing.add(row["Contract_No"].strip())
    appended = []
    for p in sorted_projects(projects):
        if p["Contract_Key"] in existing:
            continue
        values = {
            "Contract_No": p["Contract_Key"], "Project_Name": p["Project_Name_Governed"] or "",
            "Project_Short_Name": p["Project_Short_Name"] if p["Project_Name_Governed"] else "",
            "Site_Location": p["Site_Location"] or "", "Project_Type": p["Project_Type"] or "",
            "Voltage_Level": p["Voltage_Level"] or "", "Operation_Area_Code": p["Operating_Area"] or "",
            "Department_Code": p["Department_Code"] or "",
            "Consultant_ID": ";".join(current[p["Contract_Key"]]) if current and current.get(p["Contract_Key"]) else (p["Primary_Consultant_ID"] or ""),
            "Contractor_ID": p["Contractor_ID"] or "", "Project_Status": p["Project_Status"] or "",
            "Entity_Source_Type": p["Project_Entity_Source_Type"] or "",
            "Project_Name_Source": p["Project_Name_Source"] or "",
            "All_Consultant_IDs": ";".join(p["All_Consultant_IDs"]),
            "Project_Binding_Method": p["Project_Binding_Method"],
        }
        if not values["Project_Name"]:
            continue   # an UNBOUND contract is never frozen with an empty name - it is reported instead
        appended.append([values.get(c, "") for c in header])
    return header, kept, appended
