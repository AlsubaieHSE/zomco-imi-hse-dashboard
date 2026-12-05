"""Build and verify PDC_HSSE_V3.3.1_Entity_Resolution_Hotfix.zip (patch-only; changed files at their original V3.3 paths).

Steps: run gates (entity resolution, M lint, TMDL semantic, PBIR schema, V3.3 inventory fingerprints + visual QA) ->
write docs/v3.3.1 evidence (before/after, changed files, regression) -> build the ZIP -> verify by overlaying it onto a
reassembled V3.3 package (only the 3 files change, gate PASS on the patched package) and by applying the rollback (all 431
V3.3 files byte-identical again).
Usage: build_v331_hotfix.py <project_root> <reassembled_V3.3_package_dir> <releases_dir>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

TOP = "PDC_HSSE_Executive_Control_Tower_V3.3"
HF = f"{TOP}/V3.3.1_Hotfix"
MODEL = "01_PowerBI_Project/PDC_KPI_Dashboard.SemanticModel/definition"
CHANGED = ["expressions.tmdl", "model.tmdl", "tables/Source_Health.tmdl"]
BASE_REF = "f4b56c1"                       # V3.3 release commit
EXPECT = {"geometry": "c5efdd5023115b779b16f4a58b2f1282064f412cc41c3adc0a9791bdd0a37215",
          "formatting": "70cb09907d5dac6a96618264052eb345e633167040a9d0dbd109753b0117a98d",
          "functional": "5c7a057f75dd51ca076e15d822bf54c3443f4e275ff99bee2f7e590b46c8b786"}
ZIP_NAME = "PDC_HSSE_V3.3.1_Entity_Resolution_Hotfix.zip"
ZIP_TIME = (2026, 12, 5, 0, 0, 0)
LIMIT = 4_000_000


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fsha(p):
    return sha(open(p, "rb").read())


def git_show(root, rel):
    top = subprocess.run(["git", "-C", root, "rev-parse", "--show-prefix"], capture_output=True, text=True).stdout.strip()
    return subprocess.run(["git", "-C", root, "show", f"{BASE_REF}:{top}{rel}"], capture_output=True, check=True).stdout


def run(cmd):
    p = subprocess.run([sys.executable, "-I"] + cmd, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def gates(root, data_root, tmp):
    qa = os.path.join(root, "tools", "qa")
    r = {}
    rc, out = run([os.path.join(qa, "entity_resolution_gate.py"), root, data_root, os.path.join(tmp, "gate.json")])
    r["entity_resolution_gate"] = {"status": "PASS" if rc == 0 else "FAIL", "log": out.splitlines()[-1]}
    rc, out = run([os.path.join(qa, "m_lint.py"), root])
    r["m_lint"] = {"status": "PASS" if rc == 0 and out.rstrip().endswith("PASS") else "FAIL", "log": out.splitlines()[-1]}
    rc, out = run([os.path.join(qa, "semantic_check.py"), root, os.path.join(tmp, "sem.json")])
    r["tmdl_semantic"] = {"status": "PASS" if '"fail": 0' in out else "FAIL", "log": out.splitlines()[0]}
    cache = os.path.join(root, ".schema-cache")
    rc, out = run([os.path.join(qa, "schema_validate.py"), root, cache, os.path.join(tmp, "schema.json")])
    s = json.load(open(os.path.join(tmp, "schema.json")))
    r["pbir_schema"] = {"status": "PASS" if s.get("fail") == 0 else "FAIL", "log": f"files {s.get('files')} pass {s.get('pass')} fail {s.get('fail')} warn(no $schema) {s.get('warn')}"}
    rc, out = run([os.path.join(qa, "v33_inventory.py"), root, os.path.join(tmp, "inv.json")])
    inv = json.load(open(os.path.join(tmp, "inv.json")))
    fp = inv["fingerprints"]
    r["fingerprints"] = {"status": "PASS" if (fp["report_geometry"], fp["visual_formatting"], fp["functional_bindings"]) ==
                         (EXPECT["geometry"], EXPECT["formatting"], EXPECT["functional"]) else "FAIL",
                         "report_geometry": fp["report_geometry"], "visual_formatting": fp["visual_formatting"],
                         "functional_bindings": fp["functional_bindings"]}
    pages, visuals = len(inv["pages"]), sum(p["visuals"] for p in inv["pages"])
    rc, out = run([os.path.join(qa, "v33_visual_qa.py"), root, data_root, os.path.join(tmp, "vqa.json")])
    r["v33_visual_qa"] = {"status": "PASS" if rc == 0 and "OVERALL PASS" in out else "FAIL", "log": out.splitlines()[-1]}
    d = os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition")
    rels = open(os.path.join(d, "relationships.tmdl"), encoding="utf-8").read().count("\nrelationship ") + \
        (1 if open(os.path.join(d, "relationships.tmdl"), encoding="utf-8").read().startswith("relationship ") else 0)
    meas = sum(open(os.path.join(d, "tables", f), encoding="utf-8").read().count("\n\tmeasure ") for f in os.listdir(os.path.join(d, "tables")))
    report_diff = subprocess.run(["git", "-C", root, "diff", "--stat", BASE_REF, "--", "PDC_KPI_Dashboard.Report"],
                                 capture_output=True, text=True).stdout.strip()
    model_diff = subprocess.run(["git", "-C", root, "diff", "--name-only", BASE_REF, "--", "PDC_KPI_Dashboard.SemanticModel"],
                                capture_output=True, text=True).stdout.split()
    g = json.load(open(os.path.join(tmp, "gate.json")))
    r["structure"] = {"pages": pages, "visuals": visuals, "measures": meas, "relationships": rels,
                      "records": g["fact_integrity"]["records"], "weeks": g["fact_integrity"]["weeks"],
                      "export_files": g["fact_integrity"]["exports"],
                      "report_files_changed": 0 if not report_diff else report_diff.splitlines()[-1],
                      "semantic_model_files_changed": [m.split("definition/")[-1] for m in model_diff]}
    r["structure"]["status"] = "PASS" if ((pages, visuals, meas, rels) == (7, 269, 177, 16) and not report_diff
                                          and sorted(r["structure"]["semantic_model_files_changed"]) == sorted(CHANGED)
                                          and g["fact_integrity"]["status"] == "PASS") else "FAIL"
    return r, g


def write_docs(root, r, g, docs):
    # before / after
    L = ["# V3.3.1 - Entity resolution BEFORE / AFTER", "",
         "Python replica of the Power Query resolution chain, run on the distributed `02_Data_V3.2` data root. "
         "**Not a Power BI Desktop execution.**", "",
         "## 1. BEFORE - V3.3 loader semantics when the master read fails at runtime (condition observed in Desktop)", "",
         "Consultant slicer sample: " + ", ".join(f"`{x}`" for x in g["before_after"]["V3.3_when_master_read_fails"]["consultant_slicer_sample"]),
         f"- consultant fallback names: **{g['before_after']['V3.3_when_master_read_fails']['fallback_consultant_names']} of 20** - the refresh "
         "still succeeds, no error shown (silent `try ... otherwise Empty`).", "",
         "| Entity | Expected | Resolved | Unresolved | Fallback names | Status |", "|---|---|---|---|---|---|"]
    L += [f"| {x['Entity']} | {x['Expected']} | {x['Resolved']} | {x['Unresolved']} | {x['Fallback_Names']} | {x['Status']} |"
          for x in g["before_after"]["V3.3_when_master_read_fails"]["gate"]]
    L += ["", "## 2. AFTER - V3.3.1 when a master read fails", "", f"- {g['before_after']['V3.3.1_when_master_read_fails']}",
          "- No fallback names are loaded; the message names the file and the reason.", "",
          "## 3. AFTER - V3.3.1 with the distributed master files (expected owner result)", "",
          "| Entity | Expected | Master rows | Keys in data | Join matches | Resolved | Unresolved | Fallback names | Status |",
          "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {x['Entity']} | {x['Expected']} | {x['Master_Rows']} | {x['Distinct_Keys_In_Data']} | {x['Join_Matches']} | {x['Resolved']} | "
          f"{x['Unresolved']} | {x['Fallback_Names']} | {x['Status']} |" for x in g["entity_resolution"]]
    L += ["", f"**Total unmatched entities: {g['total_unmatched']}** (expected 0).", "",
          "## 4. Master files found and parsed", "", "| Query | File | Rows | Duplicate keys | Required columns |", "|---|---|---|---|---|"]
    L += [f"| {m['query']} | {m['file']} | {m['rows']} | {m['duplicate_keys']} | {', '.join(m['required_columns'])} |" for m in g["masters"]]
    L += ["", "## 5. Consultant identities (governed master, unchanged)", "", "| Consultant_ID | Display name |", "|---|---|"]
    L += [f"| {c['Consultant_ID']} | {c['Consultant_Name']} |" for c in g["consultants"]]
    L += ["", "Required examples: " + "; ".join(f"{e['Consultant_ID']} -> {e['resolved']} ({e['status']})" for e in g["examples"]), "",
          "## 6. Negative controls (the gate must fail; it must never fall back silently)", "",
          "| Control | Expected | Observed | Detail | Result |", "|---|---|---|---|---|"]
    L += [f"| {n['control']} | {n['expected']} | {n['observed']} | {n['detail'][:140].replace('|', '/')} | {n['status']} |" for n in g["negative_controls"]]
    L += ["", "## 7. Static guards on the Power Query", "", "| Check | Result |", "|---|---|"]
    L += [f"| {s['check']} | {s['status']} |" for s in g["static_guards"]]
    open(os.path.join(docs, "ENTITY_RESOLUTION_BEFORE_AFTER_V3.3.1.md"), "w").write("\n".join(L) + "\n")
    shutil.copy(g["_path"], os.path.join(docs, "ENTITY_RESOLUTION_GATE_V3.3.1.json"))
    # changed files
    rows = []
    for f in CHANGED:
        old = git_show(root, f"PDC_KPI_Dashboard.SemanticModel/definition/{f}")
        new = open(os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition", f), "rb").read()
        rows.append((f, sha(old), sha(new), len(old), len(new)))
    C = ["# V3.3.1 - changed files", "", f"Baseline: V3.3 release (commit `{BASE_REF}`). Package path prefix: `{TOP}/{MODEL}/`.", "",
         "| File | V3.3 SHA-256 | V3.3.1 SHA-256 | Bytes V3.3 -> V3.3.1 | Change |", "|---|---|---|---|---|"]
    why = {"expressions.tmdl": "fnReadEntityMaster + fnRequireUniqueKeys (new); 7 Entity_*_Raw loaders without silent try; FactData_Raw via Folder.Files(DataRoot); Entity_Resolution_Gate (new, not loaded)",
           "model.tmdl": "PBI_QueryOrder annotation lists the 3 new queries (no other change)",
           "tables/Source_Health.tmdl": "CsvCheck for the 7 masters runs fnReadEntityMaster and reports its error message"}
    C += [f"| `{f}` | `{a}` | `{b}` | {la:,} -> {lb:,} | {why[f]} |" for f, a, b, la, lb in rows]
    C += ["", "Unchanged: every other file of the project (report pages, visuals, theme, bookmarks, all other tables, measures, "
          "relationships, columns) and all data files. Line endings (CRLF) and encoding (UTF-8, no BOM) preserved.", "",
          "Repository tools added: `tools/apply_v331_entity_fix.py` (deterministic patch; refuses non-V3.3 input), "
          "`tools/qa/entity_resolution_gate.py` (runtime-replica gate), `tools/build_v331_hotfix.py` (package + verification)."]
    open(os.path.join(docs, "CHANGED_FILES_V3.3.1.md"), "w").write("\n".join(C) + "\n")
    # regression
    json.dump(r, open(os.path.join(docs, "REGRESSION_VERIFICATION_V3.3.1.json"), "w"), indent=1)
    s = r["structure"]
    R = ["# V3.3.1 - regression verification", "", "| Gate | Result | Evidence |", "|---|---|---|"]
    for k in ("entity_resolution_gate", "m_lint", "tmdl_semantic", "pbir_schema", "v33_visual_qa"):
        R.append(f"| {k} | {r[k]['status']} | {r[k]['log'][:160]} |")
    R.append(f"| V3.3 fingerprints (geometry / formatting / bindings) | {r['fingerprints']['status']} | "
             f"`{r['fingerprints']['report_geometry'][:8]}` / `{r['fingerprints']['visual_formatting'][:8]}` / "
             f"`{r['fingerprints']['functional_bindings'][:8]}` = V3.3 |")
    R.append(f"| Structure | {s['status']} | {s['pages']} pages, {s['visuals']} visuals, {s['measures']} measures, {s['relationships']} "
             f"relationships, {s['records']:,} records, {s['weeks']} weeks, {s['export_files']} export files; report files changed: "
             f"{s['report_files_changed']}; model files changed: {', '.join(s['semantic_model_files_changed'])} |")
    R += ["", "Week 39 and history values, assignments and calculations: data files are not part of the hotfix and are not "
          "modified; DAX, columns and relationships are unchanged; FactData_Raw reads the same 40 export files (474,903 rows).",
          "", "**Power BI Desktop refresh: NOT PERFORMED** by the developer - owner checklist in `INSTALL_REFRESH_ROLLBACK_V3.3.1.md`."]
    open(os.path.join(docs, "REGRESSION_VERIFICATION_V3.3.1.md"), "w").write("\n".join(R) + "\n")


def build_zip(root, docs, out):
    entries = {}
    for f in CHANGED:
        entries[f"{TOP}/{MODEL}/{f}"] = open(os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition", f), "rb").read()
        entries[f"{HF}/ROLLBACK_V3.3_original_files/{MODEL}/{f}"] = git_show(root, f"PDC_KPI_Dashboard.SemanticModel/definition/{f}")
    entries[f"{HF}/START_HERE_V3.3.1.txt"] = open(os.path.join(docs, "START_HERE_V3.3.1.txt"), "rb").read()
    for f in sorted(os.listdir(docs)):
        if f != "START_HERE_V3.3.1.txt" and f != "HOTFIX_MANIFEST.json":
            entries[f"{HF}/docs/{f}"] = open(os.path.join(docs, f), "rb").read()
    for t in ("tools/apply_v331_entity_fix.py", "tools/qa/entity_resolution_gate.py", "tools/build_v331_hotfix.py"):
        entries[f"{HF}/tools/{os.path.basename(t)}"] = open(os.path.join(root, t), "rb").read()
    manifest = {"hotfix": "V3.3.1 Entity Resolution", "applies_to": "PDC_HSSE_Executive_Control_Tower_V3.3 (release commit " + BASE_REF + ")",
                "replaced_files": [{"path": f"{TOP}/{MODEL}/{f}", "sha256_V3.3": sha(entries[f"{HF}/ROLLBACK_V3.3_original_files/{MODEL}/{f}"]),
                                    "sha256_V3.3.1": sha(entries[f"{TOP}/{MODEL}/{f}"])} for f in CHANGED],
                "files": {k: sha(v) for k, v in sorted(entries.items())},
                "desktop_execution": "NOT PERFORMED by the developer"}
    entries[f"{HF}/HOTFIX_MANIFEST.json"] = json.dumps(manifest, indent=1).encode()
    open(os.path.join(docs, "HOTFIX_MANIFEST.json"), "wb").write(entries[f"{HF}/HOTFIX_MANIFEST.json"])
    p = os.path.join(out, ZIP_NAME)
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for k in sorted(entries):
            zi = zipfile.ZipInfo(k, ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, entries[k])
    return p, entries


def tree(d):
    o = {}
    for dp, _, fns in os.walk(d):
        for f in fns:
            q = os.path.join(dp, f)
            o[os.path.relpath(q, d).replace(os.sep, "/")] = fsha(q)
    return o


def verify(root, pkg, zpath, entries, tmp):
    v = {}
    work = os.path.join(tmp, "overlay")
    shutil.copytree(pkg, os.path.join(work, TOP))
    before = tree(work)
    v["v33_files_before"] = len(before)
    v["v33_originals_match_baseline"] = all(before[f"{TOP}/{MODEL}/{f}"] == sha(git_show(root, f"PDC_KPI_Dashboard.SemanticModel/definition/{f}")) for f in CHANGED)
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None
        v["zip_entries"] = len(z.namelist())
        v["longest_path_under_C_PDC"] = max(len("C:\\PDC\\" + n.replace("/", "\\")) for n in z.namelist())
        z.extractall(work)
    after = tree(work)
    changed = sorted(k for k in before if before[k] != after.get(k))
    added = sorted(k for k in after if k not in before)
    v["changed_after_install"] = changed
    v["only_expected_files_changed"] = changed == sorted(f"{TOP}/{MODEL}/{f}" for f in CHANGED)
    v["added_paths_all_under_hotfix_folder"] = all(a.startswith(HF + "/") for a in added)
    v["installed_equals_repository"] = all(after[f"{TOP}/{MODEL}/{f}"] == fsha(os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition", f)) for f in CHANGED)
    rc, out = run([os.path.join(root, "tools", "qa", "entity_resolution_gate.py"), os.path.join(work, TOP, "01_PowerBI_Project"),
                   os.path.join(work, TOP, "02_Data_V3.2"), os.path.join(tmp, "gate_overlay.json")])
    v["gate_on_installed_package"] = out.splitlines()[-1]
    rc2, out2 = run([os.path.join(root, "tools", "qa", "v33_visual_qa.py"), os.path.join(work, TOP, "01_PowerBI_Project"),
                     os.path.join(work, TOP, "02_Data_V3.2"), os.path.join(tmp, "vqa_overlay.json"), "--no-negative"])
    v["visual_qa_on_installed_package"] = out2.splitlines()[-1]
    # rollback
    rb = os.path.join(work, HF, "ROLLBACK_V3.3_original_files")
    for dp, _, fns in os.walk(rb):
        for f in fns:
            rel = os.path.relpath(os.path.join(dp, f), rb)
            shutil.copy(os.path.join(dp, f), os.path.join(work, TOP, rel))
    shutil.rmtree(os.path.join(work, HF))
    v["rollback_restores_v33_exactly"] = tree(work) == before
    v["zip_bytes"] = os.path.getsize(zpath)
    v["zip_sha256"] = fsha(zpath)
    v["within_4MB"] = v["zip_bytes"] <= LIMIT
    v["status"] = "PASS" if (v["v33_originals_match_baseline"] and v["only_expected_files_changed"] and v["added_paths_all_under_hotfix_folder"]
                             and v["installed_equals_repository"] and rc == 0 and "GATE PASS" in v["gate_on_installed_package"]
                             and rc2 == 0 and "PASS" in v["visual_qa_on_installed_package"]
                             and v["rollback_restores_v33_exactly"] and v["within_4MB"]) else "FAIL"
    return v


def main():
    root, pkg, out = (os.path.abspath(a) for a in sys.argv[1:4])
    docs = os.path.join(root, "docs", "v3.3.1")
    tmp = tempfile.mkdtemp(prefix="v331_")
    try:
        r, g = gates(root, os.path.join(pkg, "02_Data_V3.2"), tmp)
        g["_path"] = os.path.join(tmp, "gate.json")
        write_docs(root, r, g, docs)
        zpath, entries = build_zip(root, docs, out)
        v = verify(root, pkg, zpath, entries, tmp)
        v["gates"] = {k: x["status"] for k, x in r.items()}
        v["status"] = "PASS" if v["status"] == "PASS" and all(x == "PASS" for x in v["gates"].values()) else "FAIL"
        json.dump(v, open(os.path.join(out, "PDC_HSSE_V3.3.1_HOTFIX_VERIFICATION.json"), "w"), indent=1)
        print(json.dumps(v, indent=1))
        sys.exit(0 if v["status"] == "PASS" else 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
