"""Source inventory: every input the Power BI model and the generator need, checked against a data root.

Status values: OK, MISSING, SCHEMA_ERROR, NOT SUPPLIED (optional input), INFO.
"""
import os

from . import history as H, kpis as K, sources, textio

DEPENDENCIES = {
    "data_export": "FactData_Raw -> FactData_Normalized -> FactKPI, DimProject, DimConsultant, Source_Health; generator: grain, values, history",
    "submission_register": "Submission_Register_Raw -> Fact_ConsultantSubmission (CPI page section F); optional",
    "kpi_master": "KPI_Master_Raw -> DimKPI -> FactKPI (direction, target, Is_Rated); generator: KPI reference, names, directions, targets",
    "calendar": "Calendar_Raw -> DimWeek (week labels, Submission_Deadline); generator: reporting week validation, cut-off",
    "governance": "KPI_Governance_Raw -> DimKPI (Is_Rated, approved direction); generator: KPI reference",
}


def inventory(data_root, contract, master_folder=None, routing_path=None):
    items = []
    root_ok = bool(data_root) and os.path.isdir(data_root)

    def add(**kw):
        items.append(kw)

    # consultant exports
    spec = contract["data_export"]
    folder, files = sources.discover_exports(data_root, contract) if root_ok else (None, [])
    hist = H.History(data_root, contract) if root_ok else None
    cols = [c["name"] for c in spec["columns"]]
    if not files:
        add(source="Consultant exports", path=spec["folder"].replace("\\", "/") + "/**/" + spec["file_name"], requirement="Required",
            status="MISSING", detail="no Data_Export.csv found" + ("" if folder else " (folder missing)"),
            columns=cols, grain=spec["grain"], types={c["name"]: c["type"] for c in spec["columns"]},
            naming=spec["folder_rule"], dependency=DEPENDENCIES["data_export"])
    else:
        sch = hist.schema_report()
        bad = [s for s in sch if s["missing_columns"]]
        weeks = hist.weeks()
        add(source="Consultant exports", path=spec["folder"].replace("\\", "/") + "/**/" + spec["file_name"], requirement="Required",
            status="SCHEMA_ERROR" if bad else "OK",
            detail=f"{len(files)} file(s), {len(hist.rows)} row(s), weeks {weeks[0] if weeks else '-'}..{weeks[-1] if weeks else '-'} "
                   f"({len(weeks)}), duplicate grain keys {len(hist.duplicate_grain())}",
            files=sch, columns=cols, grain=spec["grain"], types={c["name"]: c["type"] for c in spec["columns"]},
            naming=spec["folder_rule"], dependency=DEPENDENCIES["data_export"])
    # register
    regs = sources.discover_registers(data_root, contract) if root_ok else []
    rcols = [c["name"] for c in contract["submission_register"]["columns"]]
    add(source="Submission register", path="source/Consultants/**/Submission_Register.csv", requirement="Optional",
        status="OK" if regs else "NOT SUPPLIED", detail=f"{len(regs)} file(s)" if regs else "no authoritative register connected (V2.4.1 state)",
        columns=rcols, grain=contract["submission_register"]["grain"], dependency=DEPENDENCIES["submission_register"])
    # sheets
    for key, label in (("kpi_master", "KPI master"), ("calendar", "Submission calendar"), ("governance", "KPI direction change log")):
        s = contract[key]
        path = sources.resolve(data_root, s["file"]) if root_ok else None
        need = [c["name"] for c in s["columns"] if c["name"] not in s["ignored_columns"]]
        _, rep = sources.read_sheet_table(path, s["sheet"], s["skip_rows"], need)
        add(source=label, path=s["file"].replace("\\", "/"), sheet=s["sheet"], header_rule=s["header_rule"], requirement="Required",
            status=rep["status"], detail=rep["detail"], columns=need, missing_columns=rep.get("missing_columns", []),
            dependency=DEPENDENCIES[key], sha256=textio.sha256_file(path) if path and os.path.isfile(path) else None)
    # master files
    mf = master_folder or (sources.resolve(data_root, "master") if root_ok else None)
    for q, d in contract["entity_master"].items():
        fn = d["file"].split("\\")[-1]
        p = sources.find_ci(mf, fn) if mf else None
        rows = None
        status, detail = "MISSING", "file not found"
        if p and os.path.isfile(p):
            header, rows, info = textio.read_csv_raw(p)
            miss = [c for c in d["columns"] if c not in header]
            status = "SCHEMA_ERROR" if miss else "OK"
            detail = f"{len(rows)} row(s)" + (f"; missing columns {', '.join(miss)}" if miss else "")
            if fn == "projects_master.csv" and not rows:
                status, detail = "OK", "header only - contract-level freeze PENDING (names bound from the catalogue at refresh)"
        add(source=f"Entity master: {fn}", path="master/" + fn, requirement="Required" if fn != "contractor_source_map.csv" else "Optional",
            status=status, detail=detail, columns=d["columns"], dependency=f"{q} (V2.4.1 entity normalization)",
            sha256=textio.sha256_file(p) if p and os.path.isfile(p) else None)
    # anchor file of the model (FilePath_Fact_Data): only its folder is used, the workbook itself is never read
    anchor = sources.resolve(data_root, "source/PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx") if root_ok else None
    add(source="Fact anchor workbook (not read by the model)", path="source/PDC_Procedure_16_PowerBI_Project_Source_DEMO.xlsx",
        requirement="Not required", status="OK" if anchor and os.path.isfile(anchor) else "NOT SUPPLIED",
        detail="FilePath_Fact_Data only anchors the source folder; Source_Health reports it as 'Not required'",
        dependency="FactData_Raw folder anchor")
    # optional V3.0 inputs
    rp = routing_path or (sources.find_ci(mf, K.ROUTING_FILE) if mf else None)
    add(source="Approved KPI input routing", path="master/" + K.ROUTING_FILE, requirement="Optional (needed for completeness %)",
        status="OK" if rp and os.path.isfile(rp) else "NOT SUPPLIED",
        detail="routes per KPI (approved or recovered-in-force rows only)" if rp and os.path.isfile(rp) else "no approved routing - every KPI shows 'Pending classification'",
        columns=K.ROUTING_COLUMNS, dependency="generator: Input_Route, Required_Inputs, Evidence_Required")
    return {"data_root_present": root_ok, "items": items,
            "blocking": [i["source"] for i in items if i["requirement"] == "Required" and i["status"] in ("MISSING", "SCHEMA_ERROR")]}


def missing_inputs_markdown(inv):
    lines = ["| # | Input | Expected location (below pDataRoot) | Status | Why it is needed |", "|---|---|---|---|---|"]
    n = 0
    for i in inv["items"]:
        if i["status"] in ("MISSING", "SCHEMA_ERROR", "NOT SUPPLIED"):
            n += 1
            lines.append(f"| {n} | {i['source']} | `{i['path']}`{(' sheet `' + i['sheet'] + '`') if i.get('sheet') else ''} | "
                         f"{i['status']} | {i['dependency']} |")
    return "\n".join(lines)
