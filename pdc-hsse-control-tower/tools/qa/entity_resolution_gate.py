"""V3.3.1 ENTITY RESOLUTION GATE (runtime-oriented).

Part A - static guards on the Power Query (M) of the semantic model:
  every Entity_*_Raw loader reads its master through fnReadEntityMaster (no File.Contents, no `try ... otherwise Empty`),
  fnReadEntityMaster raises explicit errors and uses the shared Folder.Files(DataRoot) source, FactData_Raw lists files through
  the same source, duplicate keys raise, the Entity_Resolution_Gate diagnostic query exists, validation/fallback reporting is
  still in place (not suppressed), no fastCombine / privacy bypass was added.
Part B - Python REPLICA of the M resolution chain executed on a real data root (pDataRoot):
  fnReadEntityMaster semantics -> Entity_*_Raw -> FactData_Raw (Data_Export.csv files) -> DimConsultant, DimProject (frozen
  projects_master + catalogue), fnNormalizeContractors, fnNormalizeDepartments, Operation Area -> FactKPI consultant names.
  Counts, join counts, unmatched IDs, duplicate keys, fallback display names. Expected unmatched = 0.
Part C - BEFORE / AFTER: the V3.3 loader semantics (`try ... otherwise Empty`) vs the V3.3.1 semantics when a master read fails.
Part D - negative controls: every injected defect must make the gate FAIL (or the reader raise), never fall back silently.

This is NOT a Power BI Desktop execution; it replicates the query logic in Python.
Usage: entity_resolution_gate.py <project_root> <pDataRoot> <out.json>
"""
import copy
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile

EXPECTED = {"Consultant": 20, "Project": 99, "Contractor": 12, "Department": 4, "Operation area": 4}
EXPECTED_RECORDS, EXPECTED_WEEKS, EXPECTED_EXPORTS = 474903, 39, 40   # 20 consultants x (W39 export + W01-W38 history export)
EXAMPLES = {"CNS-01": "Faisal Ahmed Al-Qahtani", "CNS-02": "Abdullah Fawaz Al-Harbi", "CNS-03": "Khalid Mohammed Al-Dosari"}
MASTERS = {  # loader -> (file, required columns, allow header-only, key columns)
    "Entity_Consultants_Raw": ("consultants_master.csv", ["Consultant_ID", "Consultant_Name"], False, ["Consultant_ID"]),
    "Entity_Contractors_Raw": ("contractors_master.csv", ["Contractor_ID", "Contractor_Name", "Contractor_Display_Name"], False, ["Contractor_ID"]),
    "Entity_ContractorSourceMap_Raw": ("contractor_source_map.csv", ["Source_Contractor_Name", "Contractor_ID"], False, ["Source_Contractor_Name"]),
    "Entity_Departments_Raw": ("departments_master.csv", ["Department_Code", "Department_Name"], False, ["Department_Code"]),
    "Entity_OperationAreas_Raw": ("operation_areas_master.csv", ["Operation_Area_Code", "Operation_Area_Name"], False, ["Operation_Area_Code"]),
    "Entity_ProjectCatalogue_Raw": ("project_name_catalogue.csv", ["Operation_Area_Code", "Department_Code", "Slot", "Project_Name"], False,
                                    ["Operation_Area_Code", "Department_Code", "Slot"]),
    "Entity_Projects_Raw": ("projects_master.csv", ["Contract_No", "Project_Name"], True, ["Contract_No"]),
}
FALLBACK = re.compile(r"not in entity master|^Unbound project|^Unmapped")


class PDCEntityMasterError(Exception):
    pass


# ----------------------------------------------------------------------------------------------------------- Part A
def static_guards(root):
    d = os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition")
    ex = open(os.path.join(d, "expressions.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    sh = open(os.path.join(d, "tables", "Source_Health.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    model = open(os.path.join(d, "model.tmdl"), encoding="utf-8").read()
    blocks = {m.group(1): m.group(2) for m in re.finditer(r"^expression (\w+) =(.*?)(?=^expression |\Z)", ex, re.S | re.M)}
    g = []

    def chk(name, ok, detail=""):
        g.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    for q, (f, req, allow, _) in MASTERS.items():
        b = blocks.get(q, "")
        chk(f"{q}: reads via fnReadEntityMaster(\"{f}\")", f'fnReadEntityMaster("{f}"' in b)
        chk(f"{q}: no silent `otherwise Empty` / try", "otherwise" not in b and not re.search(r"\btry\b", b))
        chk(f"{q}: no direct File.Contents", "File.Contents" not in b)
        chk(f"{q}: duplicate keys raise (fnRequireUniqueKeys)", "fnRequireUniqueKeys(" in b and "Table.Distinct" not in b)
    fn = blocks.get("fnReadEntityMaster", "")
    chk("fnReadEntityMaster exists", bool(fn))
    chk("fnReadEntityMaster uses Folder.Files(DataRoot)", "Folder.Files(DataRoot)" in fn)
    chk("fnReadEntityMaster has no try/otherwise", "otherwise" not in fn and not re.search(r"\btry\b", fn))
    chk("fnReadEntityMaster raises PDC.EntityMaster (not found / columns / no rows)",
        fn.count('"PDC.EntityMaster"') >= 3 and "not found" in fn and "required column" in fn and "no data rows" in fn)
    chk("fnReadEntityMaster strips UTF-8 BOM from headers", "65279" in fn)
    chk("fnRequireUniqueKeys raises on duplicates", "error Error.Record" in blocks.get("fnRequireUniqueKeys", ""))
    fr = blocks.get("FactData_Raw", "")
    chk("FactData_Raw lists files via Folder.Files(DataRoot) (same data source as masters)",
        "Folder.Files(DataRoot)" in fr and "Folder.Files(ConsultantsFolder)" not in fr)
    chk("FactData_Raw still restricted to <DataRoot>\\source\\Consultants", "ConsultantsFolder" in fr and "Text.StartsWith" in fr)
    chk("No File.Contents on any entity master path in expressions",
        not re.search(r"File\.Contents\(FilePath_(Consultant|Contractor|Department|Operation_Area|Project)", ex))
    gate = blocks.get("Entity_Resolution_Gate", "")
    chk("Entity_Resolution_Gate diagnostic query present", "Unresolved" in gate and '"PASS"' in gate)
    csvcheck = re.search(r"CsvCheck = .*?\],\n", sh, re.S)
    chk("Source_Health master checks (CsvCheck) use fnReadEntityMaster", bool(csvcheck) and "fnReadEntityMaster(" in csvcheck.group(0)
        and "File.Contents" not in csvcheck.group(0))
    chk("Fallback reporting kept (not suppressed) in FactData_Normalized/fnNormalizeContractors",
        ex.count("not in entity master") >= 2 and "Entity_Normalization_Check" in blocks)
    chk("PBI_QueryOrder lists the new queries", all(f'"{q}"' in model for q in ("fnReadEntityMaster", "fnRequireUniqueKeys", "Entity_Resolution_Gate")))
    chk("No fastCombine / privacy bypass added", "fastCombine" not in model)
    return g


# ----------------------------------------------------------------------------------------------------------- Part B
def norm(p):
    return os.path.normpath(p).replace("/", "\\").lower()


def read_master(data_root, fname, req, allow_empty, fail=False):
    """Replica of fnReadEntityMaster."""
    if fail:
        raise PDCEntityMasterError(f"simulated read failure for {fname}")
    master = os.path.join(data_root, "master")
    hit = []
    for dp, _, fns in os.walk(data_root):
        if norm(dp) == norm(master):
            hit += [os.path.join(dp, f) for f in fns if f.lower() == fname.lower()]
    if len(hit) != 1:
        raise PDCEntityMasterError(f"Entity master file not found: {master}\\{fname}")
    rows = [r for r in csv.reader(io.StringIO(open(hit[0], "rb").read().decode("utf-8")))]
    rows = [r for r in rows if r != []]
    if not rows:
        raise PDCEntityMasterError(f"{fname}: required column(s) missing: {', '.join(req)}")
    hdr = [h.replace("﻿", "").strip() for h in rows[0]]
    missing = [c for c in req if c not in hdr]
    if missing:
        raise PDCEntityMasterError(f"{fname}: required column(s) missing: {', '.join(missing)}")
    data = [{h: (r[i].strip() or None) if i < len(r) else None for i, h in enumerate(hdr)} for r in rows[1:]]
    if not data and not allow_empty:
        raise PDCEntityMasterError(f"{fname} contains no data rows")
    return data


def load_masters(data_root, semantics="V3.3.1", fail=()):
    """V3.3.1: errors propagate. V3.3: `try ... otherwise Empty` (a failed read silently becomes an empty table)."""
    out = {}
    for q, (f, req, allow, keys) in MASTERS.items():
        try:
            rows = read_master(data_root, f, req, allow, fail=q in fail)
        except PDCEntityMasterError:
            if semantics == "V3.3":
                out[q] = []
                continue
            raise
        rows = [r for r in rows if all(r.get(k) is not None for k in keys)]
        if q == "Entity_ProjectCatalogue_Raw":
            rows = [dict(r, Slot=int(r["Slot"])) for r in rows if r.get("Project_Name")]
        kf = [tuple(str(r[k]).upper() for k in keys) for r in rows]
        dups = sorted({k for k in kf if kf.count(k) > 1})
        if dups:
            if semantics == "V3.3":   # Table.Distinct kept the first
                seen, keep = set(), []
                for r, k in zip(rows, kf):
                    if k not in seen:
                        seen.add(k)
                        keep.append(r)
                rows = keep
            else:
                raise PDCEntityMasterError(f"{f}: duplicate key(s) {', '.join('/'.join(k) for k in dups)}")
        out[q] = rows
    return out


def load_facts(data_root):
    """Replica of FactData_Raw: every non-hidden Data_Export.csv below <pDataRoot>\\source\\Consultants."""
    base = os.path.join(data_root, "source", "Consultants")
    files, rows = [], []
    for dp, _, fns in os.walk(base):
        for f in fns:
            if f == "Data_Export.csv":
                files.append(os.path.join(dp, f))
    keep = ("Consultant_ID", "Contract_No", "Project_Name", "Operating_Area", "Department", "Contractor_Name", "Contractor_ID", "Week_No")
    for p in sorted(files):
        r = csv.reader(io.StringIO(open(p, "rb").read().decode("utf-8-sig")))
        hdr = next(r)
        idx = {k: hdr.index(k) for k in keep if k in hdr}
        for row in r:
            if row:
                rows.append({k: (row[i] if i < len(row) and row[i] != "" else None) for k, i in idx.items()})
    return files, rows


def resolve(m, facts):
    """Replica of DimConsultant, DimProject (+ fnNormalizeContractors / fnNormalizeDepartments / area) and FactKPI names."""
    cons = {r["Consultant_ID"].upper(): r for r in m["Entity_Consultants_Raw"]}
    ctr = {r["Contractor_ID"].upper(): r for r in m["Entity_Contractors_Raw"]}
    cmap = {r["Source_Contractor_Name"].upper(): r["Contractor_ID"] for r in m["Entity_ContractorSourceMap_Raw"]}
    dept = {r["Department_Code"].upper(): r for r in m["Entity_Departments_Raw"]}
    area = {r["Operation_Area_Code"].upper(): r for r in m["Entity_OperationAreas_Raw"]}
    frozen = {r["Contract_No"]: r for r in m["Entity_Projects_Raw"]}
    cat = m["Entity_ProjectCatalogue_Raw"]

    def cname(cid):
        k = (cid or "").strip().upper()
        return None if k == "" else (cons[k]["Consultant_Name"] if k in cons else f"{cid} - not in entity master")

    # DimConsultant
    cids = sorted({f["Consultant_ID"].strip() for f in facts if f.get("Consultant_ID")})
    dimc = [{"Consultant_ID": c, "Consultant_Name": cname(c), "Resolved": c.upper() in cons} for c in cids]
    # DimProject
    groups = {}
    for f in facts:
        c = f.get("Contract_No")
        if c and c.strip():
            groups.setdefault(c, []).append(f)
    mn = lambda rows, k: min([r[k] for r in rows if r.get(k) is not None], default=None)
    contracts = [{"Contract_No": c, "Operating_Area": mn(rs, "Operating_Area"), "Department_Code": mn(rs, "Department"),
                  "Contractor_Name_Source": mn(rs, "Contractor_Name"), "Source_Contractor_ID": mn(rs, "Contractor_ID")}
                 for c, rs in groups.items()]
    cat_depts = {r["Department_Code"].upper() for r in cat}
    frozen_names = {r["Project_Name"] for r in frozen.values()}
    open_rows = {}
    for p in contracts:
        if p["Contract_No"].strip() in frozen:
            p["Project_Name"], p["Binding"] = frozen[p["Contract_No"].strip()]["Project_Name"], "Frozen: projects_master.csv"
        else:
            a = (p["Operating_Area"] or "").strip().upper()
            dk = (p["Department_Code"] or "").strip().upper()
            open_rows.setdefault((a, dk if dk in cat_depts else "*"), []).append(p)
    free = {}
    for r in sorted(cat, key=lambda r: r["Slot"]):
        if r["Project_Name"] not in frozen_names:
            free.setdefault((r["Operation_Area_Code"].upper(), r["Department_Code"].upper()), []).append(r)
    for g, ps in open_rows.items():
        for i, p in enumerate(sorted(ps, key=lambda x: x["Contract_No"].strip())):
            lst = free.get(g, [])
            p["Project_Name"] = lst[i]["Project_Name"] if i < len(lst) else f"Unbound project {p['Contract_No']}"
            p["Binding"] = "Catalogue" if i < len(lst) else "UNBOUND"
    for p in contracts:
        key = (p["Contractor_Name_Source"] or "").strip().upper()
        sid = (p["Source_Contractor_ID"] or "").strip()
        last = key.split(" ")[-1] if key else ""
        n = (ord(last) - 64) if len(last) == 1 and "A" <= last <= "Z" else (int(last) if last.isdigit() else None)
        rule = f"CTR-{n:02d}" if n and 1 <= n <= 99 else None
        p["Contractor_ID"] = None if key == "" else (sid or cmap.get(key) or rule)
        k = (p["Contractor_ID"] or "").upper()
        p["Contractor_Name"] = (None if key == "" else ctr[k]["Contractor_Display_Name"] if k in ctr else
                                f"{p['Contractor_ID']} - not in entity master" if p["Contractor_ID"] else "Unmapped contractor - see Entity_Master_Review")
        p["Contractor_Resolved"] = k in ctr
        dk = (p["Department_Code"] or "").strip().upper()
        p["Department"] = dept[dk]["Department_Name"] if dk in dept else p["Department_Code"]
        p["Department_Resolved"] = dk in dept
        ak = (p["Operating_Area"] or "").strip().upper()
        p["Operation_Area_Name"] = area[ak]["Operation_Area_Name"] if ak in area else p["Operating_Area"]
        p["Area_Resolved"] = ak in area
    # FactKPI consultant names (row level)
    fact_names = {}
    for f in facts:
        fact_names.setdefault(f.get("Consultant_ID"), cname(f.get("Consultant_ID")))
    fact_unres = sorted(c for c, nm in fact_names.items() if c and FALLBACK.search(nm or ""))
    fact_rows_fallback = sum(1 for f in facts if f.get("Consultant_ID") in fact_unres)

    def row(entity, keys, unresolved, fallback_names, master_rows, joined):
        n, u = len(set(keys)), sorted(set(unresolved))
        return {"Entity": entity, "Expected": EXPECTED[entity.split(" (")[0].replace(" name on KPI rows", "")], "Master_Rows": master_rows,
                "Distinct_Keys_In_Data": n, "Join_Matches": joined, "Resolved": n - len(u), "Unresolved": len(u),
                "Unresolved_Keys": u[:10], "Fallback_Names": fallback_names,
                "Status": "PASS" if not u and fallback_names == 0 and n == EXPECTED[entity.split(" (")[0].replace(" name on KPI rows", "")] else "FAIL"}

    gate = [
        row("Consultant (DimConsultant)", cids, [c["Consultant_ID"] for c in dimc if not c["Resolved"]],
            sum(1 for c in dimc if FALLBACK.search(c["Consultant_Name"] or "")), len(cons), sum(c["Resolved"] for c in dimc)),
        row("Consultant name on KPI rows (FactKPI)", [c for c in fact_names if c], fact_unres, len(fact_unres), len(cons),
            len(facts) - fact_rows_fallback),
        row("Project (DimProject)", [p["Contract_No"] for p in contracts], [p["Contract_No"] for p in contracts if p["Binding"] == "UNBOUND"],
            sum(1 for p in contracts if FALLBACK.search(p["Project_Name"] or "")), len(frozen), sum(p["Binding"] != "UNBOUND" for p in contracts)),
        row("Contractor (DimProject)", [p["Contractor_ID"] for p in contracts if p["Contractor_ID"]],
            [p["Contractor_ID"] or p["Contract_No"] for p in contracts if not p["Contractor_Resolved"]],
            sum(1 for p in contracts if FALLBACK.search(p["Contractor_Name"] or "")), len(ctr), sum(p["Contractor_Resolved"] for p in contracts)),
        row("Department (DimProject)", [p["Department_Code"] for p in contracts if p["Department_Code"]],
            [p["Department_Code"] for p in contracts if not p["Department_Resolved"]], 0, len(dept), sum(p["Department_Resolved"] for p in contracts)),
        row("Operation area (DimProject)", [p["Operating_Area"] for p in contracts if p["Operating_Area"]],
            [p["Operating_Area"] for p in contracts if not p["Area_Resolved"]], 0, len(area), sum(p["Area_Resolved"] for p in contracts)),
    ]
    return gate, dimc, contracts


def master_report(m):
    rep = []
    for q, (f, req, allow, keys) in MASTERS.items():
        rows = m[q]
        kf = [tuple(str(r[k]).upper() for k in keys) for r in rows]
        rep.append({"query": q, "file": f, "found_and_parsed": True, "rows": len(rows),
                    "duplicate_keys": len(kf) - len(set(kf)), "required_columns": req})
    return rep


# ----------------------------------------------------------------------------------------------------------- Part D
def negative_controls(data_root, facts):
    res = []

    def run(name, mutate=None, fact_mut=None, root_override=None, expect="FAIL"):
        tmp = tempfile.mkdtemp(prefix="v331nc_")
        try:
            shutil.copytree(os.path.join(data_root, "master"), os.path.join(tmp, "master"))
            if mutate:
                mutate(os.path.join(tmp, "master"))
            f2 = copy.deepcopy(facts) if fact_mut else facts
            if fact_mut:
                fact_mut(f2)
            try:
                m = load_masters(root_override(tmp) if root_override else tmp)
                gate, _, _ = resolve(m, f2)
                outcome = "PASS" if all(r["Status"] == "PASS" for r in gate) else "FAIL"
                why = "; ".join(f"{r['Entity']}: unresolved {r['Unresolved']} {r['Unresolved_Keys']}" for r in gate if r["Status"] != "PASS")
            except PDCEntityMasterError as e:
                # report the path relative to the (temporary) pDataRoot - no machine-specific path in the evidence
                msg = str(e).replace(os.path.dirname(tmp), "<parent of pDataRoot>") if root_override else str(e).replace(tmp, "<pDataRoot>")
                outcome, why = "FAIL", f"refresh stops: PDC.EntityMaster - {msg}"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        res.append({"control": name, "expected": expect, "observed": outcome, "detail": why or "all entities resolved",
                    "status": "PASS" if outcome == expect else "FAIL"})

    def edit(fname, fn):
        def m(d):
            p = os.path.join(d, fname)
            s = open(p, "rb").read().decode("utf-8")
            open(p, "wb").write(fn(s).encode("utf-8"))
        return m

    run("Missing consultants_master.csv", lambda d: os.remove(os.path.join(d, "consultants_master.csv")))
    run("Renamed key header (Consultant_ID -> ConsultantID)", edit("consultants_master.csv", lambda s: s.replace("Consultant_ID", "ConsultantID", 1)))
    run("Duplicate consultant key (CNS-01 twice)", edit("consultants_master.csv", lambda s: s + s.splitlines()[1] + "\r\n"))
    run("Header-only consultants master (no rows)", edit("consultants_master.csv", lambda s: s.splitlines()[0] + "\r\n"))
    run("Contractor CTR-05 removed from contractors_master.csv", edit("contractors_master.csv", lambda s: "\r\n".join(
        ln for ln in s.splitlines() if not ln.startswith("CTR-05,")) + "\r\n"))
    run("Unknown consultant ID in data (CNS-99)", fact_mut=lambda f: f[0].__setitem__("Consultant_ID", "CNS-99"))
    run("Department code missing from departments_master.csv", edit("departments_master.csv", lambda s: "\r\n".join(s.splitlines()[:-1]) + "\r\n"))
    run("pDataRoot pointing one level too high (no master folder)", root_override=lambda t: os.path.dirname(t))
    run("POSITIVE: UTF-8 BOM + padded header names are tolerated",
        edit("consultants_master.csv", lambda s: "﻿" + s.replace("Consultant_ID,", " Consultant_ID ,", 1)), expect="PASS")
    return res


def main():
    root, data_root, out = sys.argv[1], sys.argv[2], sys.argv[3]
    static = static_guards(root)
    files, facts = load_facts(data_root)
    m = load_masters(data_root)
    gate, dimc, contracts = resolve(m, facts)
    weeks = len({f["Week_No"] for f in facts if f.get("Week_No")})
    integrity = {"exports": len(files), "records": len(facts), "weeks": weeks,
                 "status": "PASS" if (len(files), len(facts), weeks) == (EXPECTED_EXPORTS, EXPECTED_RECORDS, EXPECTED_WEEKS) else "FAIL"}
    examples = [{"Consultant_ID": k, "expected": v, "resolved": next((c["Consultant_Name"] for c in dimc if c["Consultant_ID"] == k), None)}
                for k, v in EXAMPLES.items()]
    for e in examples:
        e["status"] = "PASS" if e["expected"] == e["resolved"] else "FAIL"
    # Part C - before/after under a failed master read (the condition observed in Desktop)
    allq = tuple(MASTERS)
    before_fail, _, _ = resolve(load_masters(data_root, "V3.3", fail=allq), facts)
    _, before_dimc, _ = resolve(load_masters(data_root, "V3.3", fail=allq), facts)
    before_ok, _, _ = resolve(load_masters(data_root, "V3.3"), facts)
    try:
        load_masters(data_root, "V3.3.1", fail=allq)
        after_fail = "NO ERROR (unexpected)"
    except PDCEntityMasterError as e:
        after_fail = f"Refresh stops with PDC.EntityMaster error: {e}"
    before_after = {
        "V3.3_when_master_read_fails": {"gate": before_fail,
                                        "consultant_slicer_sample": [c["Consultant_Name"] for c in before_dimc[:3]],
                                        "fallback_consultant_names": sum(1 for c in before_dimc if FALLBACK.search(c["Consultant_Name"]))},
        "V3.3_when_master_read_succeeds": {"all_pass": all(r["Status"] == "PASS" for r in before_ok)},
        "V3.3.1_when_master_read_fails": after_fail,
        "V3.3.1_when_master_read_succeeds": {"gate": gate},
    }
    neg = negative_controls(data_root, facts)
    res = {"note": "Python replica of the Power Query resolution chain; NOT a Power BI Desktop execution.",
           "data_root": os.path.basename(os.path.normpath(data_root)),
           "static_guards": static, "masters": master_report(m), "fact_integrity": integrity, "entity_resolution": gate,
           "examples": examples, "consultants": [{k: c[k] for k in ("Consultant_ID", "Consultant_Name")} for c in dimc],
           "before_after": before_after, "negative_controls": neg}
    ok = (all(g["status"] == "PASS" for g in static) and integrity["status"] == "PASS" and all(r["Status"] == "PASS" for r in gate)
          and all(e["status"] == "PASS" for e in examples) and all(n["status"] == "PASS" for n in neg)
          and sum(r["Unresolved"] for r in gate) == 0 and before_after["V3.3_when_master_read_fails"]["fallback_consultant_names"] == 20
          and after_fail.startswith("Refresh stops"))
    res["total_unmatched"] = sum(r["Unresolved"] for r in gate)
    res["status"] = "PASS" if ok else "FAIL"
    json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"static guards {sum(g['status'] == 'PASS' for g in static)}/{len(static)} PASS")
    for g in static:
        if g["status"] != "PASS":
            print("  FAIL", g["check"])
    print("facts", integrity)
    for r in gate:
        print(f"  {r['Entity']:<40} expected {r['Expected']:>3} data {r['Distinct_Keys_In_Data']:>3} resolved {r['Resolved']:>3} "
              f"unresolved {r['Unresolved']} fallback {r['Fallback_Names']} -> {r['Status']}")
    print("examples", [(e["Consultant_ID"], e["resolved"], e["status"]) for e in examples])
    print("BEFORE (V3.3, failed read):", before_after["V3.3_when_master_read_fails"]["consultant_slicer_sample"],
          "fallback names", before_after["V3.3_when_master_read_fails"]["fallback_consultant_names"])
    print("AFTER  (V3.3.1, failed read):", after_fail)
    for n in neg:
        print(f"  NC {n['control']:<62} expected {n['expected']} observed {n['observed']} -> {n['status']}")
    print("TOTAL UNMATCHED", res["total_unmatched"], "GATE", res["status"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
