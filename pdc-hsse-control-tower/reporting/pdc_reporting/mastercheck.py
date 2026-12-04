"""Integrity check of the governed entity master files on their own (no exports needed).

Used for the GENERATOR_READY state: it validates the consultant, contractor, department, area and catalogue masters
and previews the workbook file names, without assigning any contract to anyone.
"""
import collections
import re

from . import entities, model, textio
from .textio import md_table

ID_PATTERNS = {"consultants": r"^CNS-\d{2}$", "contractors": r"^CTR-\d{2}$"}


def check(master_folder, contract, week_no=39):
    m = entities.Master(master_folder, contract)
    out = []

    def add(area, name, ok, detail, severity="FAIL"):
        out.append({"area": area, "check": name, "status": "PASS" if ok else severity, "detail": detail})

    for key, info in m.files.items():
        add("files", f"{info['file']} present", info["present"] or key in ("source_map", "projects"),
            f"{info['rows']} row(s)" if info["present"] else "missing", "FAIL" if key not in ("source_map", "projects") else "INFO")

    def raw(key):
        p = m.files[key]["path"]
        return textio.read_csv_dicts(p)[1] if p else []

    cons = raw("consultants")
    ids = [r.get("Consultant_ID", "").strip() for r in cons]
    dup = sorted(k for k, n in collections.Counter(i.upper() for i in ids).items() if n > 1)
    add("consultants", "Consultant_ID unique", not dup, f"{len(ids)} ID(s); duplicates: {dup or 'none'}")
    bad = [i for i in ids if not re.match(ID_PATTERNS["consultants"], i)]
    add("consultants", "Consultant_ID format CNS-nn", not bad, f"non-conforming: {bad or 'none'}", "WARN")
    names = [r.get("Consultant_Name", "").strip() for r in cons]
    add("consultants", "Full name present and unique", all(names) and len(set(names)) == len(names),
        f"{len(set(n for n in names if n))} distinct full name(s)")
    add("consultants", "Short name present", all(r.get("Consultant_Short_Name", "").strip() for r in cons), "full, short and ID kept in separate fields")
    comp = [r["Consultant_ID"] for r in cons if (r.get("Consultant_Company") or "").strip()]
    add("consultants", "Consultant company blank (no authoritative source)", not comp, f"with a company: {comp or 'none'}")
    ctr = raw("contractors")
    cids = [r.get("Contractor_ID", "").strip() for r in ctr]
    dup = sorted(k for k, n in collections.Counter(i.upper() for i in cids).items() if n > 1)
    add("contractors", "Contractor_ID unique", not dup, f"{len(cids)} ID(s); duplicates: {dup or 'none'}")
    bad = [i for i in cids if not re.match(ID_PATTERNS["contractors"], i)]
    add("contractors", "Contractor_ID format CTR-nn", not bad, f"non-conforming: {bad or 'none'}", "WARN")
    disp = [r.get("Contractor_Display_Name", "").strip() for r in ctr]
    add("contractors", "Display name present and unique", all(disp) and len(set(disp)) == len(disp), f"{len(set(disp))} distinct display name(s)")
    notfic = [r["Contractor_ID"] for r in ctr if (r.get("Fictional_Name") or "").strip().upper() != "Y"]
    add("contractors", "Every contractor flagged fictional (synthetic performance data)", not notfic, f"not flagged: {notfic or 'none'}")
    smap = raw("source_map")
    orphan = [r["Source_Contractor_Name"] for r in smap if (r.get("Contractor_ID") or "").strip().upper() not in m.contractors]
    add("contractors", "Source map targets exist", not orphan, f"map rows pointing to unknown IDs: {orphan or 'none'}")
    for key, code in (("departments", "Department_Code"), ("areas", "Operation_Area_Code")):
        rows = raw(key)
        codes = [r.get(code, "").strip().upper() for r in rows]
        dup = sorted(k for k, n in collections.Counter(codes).items() if n > 1)
        add(key, f"{code} unique", not dup, f"{len(codes)} code(s); duplicates: {dup or 'none'}")
    cat = m.catalogue
    slots = collections.Counter((r["Area_Key"], r["Dept_Key"], r["Slot"]) for r in cat)
    add("catalogue", "Slot unique per Area x Department", all(n == 1 for n in slots.values()), f"{len(cat)} slot(s)")
    cnames = collections.Counter(r["Project_Name"] for r in cat)
    dupn = sorted(k for k, n in cnames.items() if n > 1)
    add("catalogue", "Project names unique across the catalogue", not dupn, f"duplicates: {dupn[:10] or 'none'}")
    unknown_area = sorted({r["Area_Key"] for r in cat if r["Area_Key"] not in m.areas})
    unknown_dep = sorted({r["Dept_Key"] for r in cat if r["Dept_Key"] != "*" and r["Dept_Key"] not in m.departments})
    add("catalogue", "Catalogue areas/departments exist in the masters", not unknown_area and not unknown_dep,
        f"unknown areas {unknown_area or 'none'}; unknown departments {unknown_dep or 'none'}")
    groups = collections.Counter((r["Area_Key"], r["Dept_Key"]) for r in cat)
    add("catalogue", "Capacity per Area x Department group", True,
        f"{len(groups)} group(s), slots per group: {sorted(set(groups.values()))}", "INFO")
    fz = m.frozen
    hdr = m.frozen_header
    add("projects", "projects_master.csv header compatible with V2.4.1", all(c in hdr for c in entities.FROZEN_HEADER_V241) if hdr else False,
        f"columns: {len(hdr)}")
    add("projects", "Contract-level freeze", bool(fz), f"{len(fz)} frozen contract(s)" if fz else
        "header only - PENDING: needs the contract-level consultant exports (no contract number or assignment is invented)", "PENDING")
    if fz:
        unknown_c = sorted({r.get("Consultant_ID", "") for r in textio.read_csv_dicts(m.files["projects"]["path"])[1]
                            for x in [r.get("Consultant_ID", "")] if x and any(i.strip().upper() not in m.consultants for i in x.split(";"))})
        add("projects", "Frozen consultants exist in the master", not unknown_c, f"unknown: {unknown_c or 'none'}")
    preview = [{"Consultant_ID": r["Consultant_ID"], "Consultant_Name": r["Consultant_Name"], "Consultant_Short_Name": r["Consultant_Short_Name"],
                "Workbook_File": model.workbook_file_name(r["Consultant_ID"], r["Consultant_Name"], week_no)}
               for r in sorted(m.consultants.values(), key=lambda x: x["Consultant_ID"])]
    status = "FAIL" if any(c["status"] == "FAIL" for c in out) else ("PENDING" if any(c["status"] == "PENDING" for c in out) else "PASS")
    return {"result": status, "checks": out, "workbook_name_preview": preview, "fingerprint": m.fingerprint()}


def to_md(res, week_no=39):
    return "\n".join([
        "# Governed entity master check", "",
        f"Result: **{res['result']}** (PENDING = the contract-level freeze still needs the consultant exports).", "",
        md_table(["Area", "Check", "Status", "Detail"], [[c["area"], c["check"], c["status"], c["detail"]] for c in res["checks"]]), "",
        f"## Workbook file names for week {week_no} (preview - no contract is assigned by this preview)", "",
        md_table(["Consultant_ID", "Full name", "Short name", "Workbook file"],
                 [[p["Consultant_ID"], p["Consultant_Name"], p["Consultant_Short_Name"], p["Workbook_File"]] for p in res["workbook_name_preview"]]), "",
        "## File fingerprints (SHA-256)", "", md_table(["File", "SHA-256"], [[k, v or "missing"] for k, v in sorted(res["fingerprint"].items())])])
