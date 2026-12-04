r"""V3.0 Power BI regression gate - STATIC checks only.

    python3 tools/qa/v30_regression.py [--baseline-ref 1d29145 | --baseline-dir DIR] [--out docs/qa/v3.0] [--schema-cache .schema-cache]

V3.0 (consultant reporting package) does not change the Power BI project. This gate proves it against the V2.4.1 baseline
(git 1d29145): byte-identical PBIP files, the before/after fingerprint (pages, visuals, report files, measures, relationships,
columns), the frozen Consultant Performance Intelligence page gate and dependency check, Power Query lint, portability,
schema, semantic, layout and geometry audits, the governed entity master check, and the generator's ingestion contract
re-derived from the PBIP. Power BI Desktop checks (refresh, rendering, PDF export) cannot run here: they are reported as
NOT TESTED, never as PASS.
Writes <out>/v30_regression_results.json and <out>/POWERBI_REGRESSION_REPORT_V3.0.md. Exit code 1 if any static check fails.
Never writes outside <out>; tracked V2.4.1 QA records are left untouched.
"""
import argparse, datetime, glob, hashlib, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HERE))                 # pdc-hsse-control-tower
PY = [sys.executable, "-I"]
CPI_PAGE = "a91c7e26b53d405fb183"
LOCAL_ONLY = {"localSettings.json", "cache.abf"}            # Microsoft-recommended PBIP exclusions (.gitignore)
EXPECTED = {"pages": 7, "visuals": 269, "measures": 177, "relationships": 16}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pbip_files(root):
    """SHA-256 of every file of the Power BI project (the .pbip, *.Report, *.SemanticModel), local-only files excluded."""
    out = {}
    for top in sorted(os.listdir(root)):
        p = os.path.join(root, top)
        if os.path.isfile(p) and top.endswith(".pbip"):
            out[top] = sha(p)
        elif os.path.isdir(p) and top.endswith((".Report", ".SemanticModel")):
            for dp, dns, fns in os.walk(p):
                dns.sort()
                for fn in sorted(fns):
                    if os.path.basename(dp) == ".pbi" and fn in LOCAL_ONLY:
                        continue
                    f = os.path.join(dp, fn)
                    out[os.path.relpath(f, root).replace(os.sep, "/")] = sha(f)
    return out


def run(cmd):
    r = subprocess.run(PY + cmd, capture_output=True, text=True, cwd=PROJ)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-ref", default="1d29145")
    ap.add_argument("--baseline-dir")
    ap.add_argument("--out", default=os.path.join(PROJ, "docs", "qa", "v3.0"))
    ap.add_argument("--schema-cache", default=os.path.join(PROJ, ".schema-cache"))
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    q = HERE
    checks, notes = [], []

    def add(cid, name, status, evidence, area="static"):
        checks.append({"id": cid, "area": area, "check": name, "status": status, "evidence": evidence})

    with tempfile.TemporaryDirectory() as tmp:
        if a.baseline_dir:
            base, base_label = os.path.abspath(a.baseline_dir), f"folder {os.path.basename(os.path.abspath(a.baseline_dir))}"
        else:
            base, base_label = os.path.join(tmp, "baseline"), f"git {a.baseline_ref}"
            os.makedirs(base)
            tar = subprocess.run(["git", "-C", PROJ, "archive", a.baseline_ref, "."], check=True, capture_output=True).stdout
            subprocess.run(["tar", "-x", "-C", base], input=tar, check=True)
        if not glob.glob(os.path.join(base, "*.pbip")):
            sys.exit(f"baseline {base_label} holds no .pbip - nothing to compare")

        # R01 byte identity of the whole Power BI project
        fb, fa = pbip_files(base), pbip_files(PROJ)
        changed = sorted(k for k in set(fb) & set(fa) if fb[k] != fa[k])
        added, removed = sorted(set(fa) - set(fb)), sorted(set(fb) - set(fa))
        add("R01", "Power BI project byte-identical to the V2.4.1 baseline (.pbip, report, semantic model)",
            "PASS" if not (changed or added or removed) else "FAIL",
            f"{len(fb)} baseline files vs {len(fa)} current (local-only .pbi/localSettings.json and .pbi/cache.abf excluded); "
            f"changed: {changed or 'none'}; added: {added or 'none'}; removed: {removed or 'none'}")

        # R02-R06 before/after fingerprint
        before = os.path.join(out, f"BEFORE_fingerprint_V2.4.1_{a.baseline_ref}.json")
        rc, txt = run([os.path.join(q, "release_fingerprint.py"), "record", base, before])
        snap = json.load(open(before))
        rc, txt = run([os.path.join(q, "release_fingerprint.py"), "compare", PROJ, before,
                       os.path.join(out, "AFTER_fingerprint_compare.json"), os.path.join(out, "fingerprint_compare.md")])
        fp = json.load(open(os.path.join(out, "AFTER_fingerprint_compare.json")))
        n_pages, n_vis = len(snap["pages"]), sum(len(p["visuals"]) for p in snap["pages"].values())
        n_meas, n_rel = len(snap["measures"]), len(snap["relationships"])
        counts_ok = (n_pages, n_vis, n_meas, n_rel) == tuple(EXPECTED[k] for k in ("pages", "visuals", "measures", "relationships"))
        add("R02", f"Baseline inventory = {EXPECTED['pages']} pages, {EXPECTED['visuals']} visuals, {EXPECTED['measures']} measures, "
                   f"{EXPECTED['relationships']} relationships", "PASS" if counts_ok else "FAIL",
            f"baseline holds {n_pages} pages, {n_vis} visuals, {len(snap['report_files'])} report files, {n_meas} measures, "
            f"{n_rel} relationships, {len(snap['tables'])} tables")
        for i, c in enumerate(fp["checks"]):
            add(f"R{3 + i:02d}", c["check"], c["status"], c["evidence"])
        add("R08", "No model object added (V3.0 makes no semantic-model change)",
            "PASS" if not fp["measures_added"] and not fp["columns_added"] else "FAIL",
            f"measures added: {fp['measures_added'] or 'none'}; columns/tables added: {fp['columns_added'] or 'none'}")

        # R09-R10 frozen Consultant Performance Intelligence page
        rc, txt = run([os.path.join(q, "consultant_baseline.py"), "verify", PROJ, os.path.join(PROJ, "CONSULTANT_APPROVED_BASELINE.json"),
                       os.path.join(out, "consultant_gate.md")])
        add("R09", "Consultant Performance Intelligence = approved baseline (every visual x 11 attributes, every file)",
            "PASS" if rc == 0 else "FAIL", (txt.strip().splitlines() or ["no output"])[0] + " - see consultant_gate.md")
        rc, txt = run([os.path.join(q, "protection_check.py"), PROJ, os.path.join(out, "protection_check.md")])
        sub = [l.strip() for l in txt.splitlines() if l.strip().startswith(("PASS ", "FAIL "))]
        add("R10", "Consultant page dependency protection (measures, tables, Power Query, relationships, theme, report settings, page order)",
            "PASS" if rc == 0 else "FAIL", f"{sum(s.startswith('PASS') for s in sub)}/{len(sub)} sub-checks PASS - see protection_check.md")

        # R11 Power Query lint
        rc, txt = run([os.path.join(q, "m_lint.py"), PROJ, os.path.join(out, "m_lint.json")])
        add("R11", "Power Query lint (syntax + unresolved identifiers, every query and partition)", "PASS" if rc == 0 else "FAIL",
            (txt.strip().splitlines() or ["no output"])[0])

        # R12 portability
        rc, txt = run([os.path.join(q, "portability_check.py"), PROJ, os.path.join(out, "portability_check.json")])
        pc = json.load(open(os.path.join(out, "portability_check.json")))
        blocking = [h for h in pc["absolute_path_hits"] if not h["allowed_default_of_pDataRoot"]]
        add("R12", "Portability: pDataRoot is a parameter, every file source is rooted on it, no other absolute path in the project",
            pc["status"], f"pDataRoot parameter: {pc['pDataRoot_is_parameter']}; source queries: {len(pc['source_queries'])}, not rooted: "
                          f"{pc['source_queries_not_rooted'] or 'none'}; blocking absolute paths: {[(h['file'], h['line']) for h in blocking] or 'none'} "
                          f"(the pDataRoot DEFAULT value is the one allowed literal)")

        # R13 schema validation
        if os.path.isdir(a.schema_cache) and os.listdir(a.schema_cache):
            rc, txt = run([os.path.join(q, "schema_validate.py"), PROJ, a.schema_cache, os.path.join(out, "release_schema_validation.json")])
            sv = json.load(open(os.path.join(out, "release_schema_validation.json")))
            add("R13", "JSON schema validation (PBIR / PBIP / report definition files)", "PASS" if sv["fail"] == 0 else "FAIL",
                f"{sv['files']} files: pass {sv['pass']}, fail {sv['fail']}, warn {sv['warn']} (warn = JSON file that declares no $schema, "
                f"e.g. QA records and the generator contract)")
        else:
            add("R13", "JSON schema validation (PBIR / PBIP / report definition files)", "NOT TESTED",
                f"no schema cache at {os.path.basename(a.schema_cache)} (first run needs network access to developer.microsoft.com)")

        # R14 semantic check
        rc, txt = run([os.path.join(q, "semantic_check.py"), PROJ, os.path.join(out, "release_semantic_validation.json")])
        sm = json.load(open(os.path.join(out, "release_semantic_validation.json")))
        lex = re.search(r"lexical balance issues: (\d+)", txt)
        add("R14", "Semantic check (every visual field reference resolves; measures, relationships, DAX lexical balance)",
            "PASS" if sm["summary"]["fail"] == 0 and lex and lex.group(1) == "0" else "FAIL",
            f"fail {sm['summary']['fail']}, warn {sm['summary']['warn']}; {sm['inventory']['measure_count']} measures, "
            f"{len(sm['inventory']['relationships'])} relationships, {sm['inventory']['pages']} pages, "
            f"{sm['inventory']['field_refs_checked']} field references; lexical issues {lex.group(1) if lex else '?'}")

        # R15 structural regression vs the baseline
        rc, txt = run([os.path.join(q, "regression_check.py"), base, PROJ, os.path.join(out, f"regression_check_vs_V2.4.1.json")])
        rg = json.load(open(os.path.join(out, "regression_check_vs_V2.4.1.json")))
        ok = (not rg["measures"]["removed"] and not rg["measures"]["expression_changed"] and not rg["measures"]["format_changed"]
              and not rg["measures"]["added"] and not rg["relationships"]["removed"] and not rg["relationships"]["added"]
              and not rg["tables"]["removed"] and not rg["tables"]["added"] and not rg["tables"]["modified"]
              and rg["pages"]["order_preserved"] and not rg["pages"]["removed"] and not rg["pages"]["renamed"]
              and not rg["pages"]["page_json_changed"] and not rg["visuals"]["removed"] and not rg["visuals"]["changed"]
              and not rg["visuals"]["added"])
        add("R15", "Structural regression vs V2.4.1 (measures, relationships, tables, pages, visuals)", "PASS" if ok else "FAIL",
            f"measures {rg['measures']['baseline']} -> {rg['measures']['current']}; relationships {rg['relationships']['baseline']} -> "
            f"{rg['relationships']['current']}; tables modified {rg['tables']['modified'] or 'none'}; visuals unchanged "
            f"{rg['visuals']['unchanged']}, changed {len(rg['visuals']['changed'])}, added {rg['visuals']['added']}")

        # R16 formatting properties
        rc, txt = run([os.path.join(q, "format_props_check.py"), PROJ, base])
        open(os.path.join(out, "format_property_check.txt"), "w").write(txt)
        newc = re.search(r"new property combos vs baseline: (\d+)", txt)
        add("R16", "No new / unconfirmed formatting property combinations vs V2.4.1", "PASS" if newc and newc.group(1) == "0" else "FAIL",
            f"new property combinations: {newc.group(1) if newc else '?'}")

        # R17 geometry and text-fit audit
        rc, txt = run([os.path.join(q, "visual_audit.py"), PROJ, os.path.join(out, "VISUAL_GEOMETRY_AUDIT_V3.0.json")])
        va = json.load(open(os.path.join(out, "VISUAL_GEOMETRY_AUDIT_V3.0.json")))
        geo_bad = [p["displayName"] for p in va["pages"].values() if p["geometry_status"] != "PASS"]
        trunc_editable = [p["displayName"] for p in va["pages"].values() if not p["frozen"] and p["text_fit_predicted_truncations"]]
        frozen_trunc = sum(p["text_fit_predicted_truncations"] for p in va["pages"].values() if p["frozen"])
        tracked = os.path.join(PROJ, "VISUAL_GEOMETRY_AUDIT.json")
        same = os.path.isfile(tracked) and json.load(open(tracked)) == va
        add("R17", "Geometry audit PASS on all pages; 0 predicted truncations on editable pages", "PASS" if not geo_bad and not trunc_editable else "FAIL",
            f"geometry failures: {geo_bad or 'none'}; editable pages with predicted truncations: {trunc_editable or 'none'}; "
            f"identical to the V2.4.1 audit record: {same}")
        add("R18", "Consultant page text-fit (known issue, deferred by instruction - not fixed in V3.0)", "DEFERRED",
            f"{frozen_trunc} predicted truncation(s) on the frozen page, unchanged from V2.4.1; the page is not edited in this release")

        # R19 layout
        rc, txt = run([os.path.join(q, "layout_check.py"), PROJ, os.path.join(out, "layout_check.json")])
        lc = json.load(open(os.path.join(out, "layout_check.json")))
        bad = {pg: v for pg, v in lc.items() if v["out_of_bounds"] or v["broken_interactions"] or v["unexpected_overlaps"]}
        clip = {pg: len(v["clipping_risks"]) for pg, v in lc.items() if v["clipping_risks"]}
        add("R19", "Layout: no visual out of bounds, no broken interaction, no unexpected overlap", "PASS" if not bad else "FAIL",
            f"pages with layout faults: {list(bad) or 'none'}; clipping risks (static estimate): {clip or 'none'}")

        # R20 entity master
        rc, txt = run([os.path.join(os.path.dirname(HERE), "entity_master.py"), "--check", os.path.join(PROJ, "entity_master")])
        add("R20", "Governed entity master check (the files the model reads under master\\)", "PASS" if rc == 0 else "FAIL",
            (txt.strip().splitlines() or ["no output"])[-1])

        # R21 drill-through definitions (page bindings) intact
        def bindings(root):
            out = {}
            for f in sorted(glob.glob(os.path.join(root, "*.Report", "definition", "pages", "*", "page.json"))):
                p = json.load(open(f, encoding="utf-8"))
                if p.get("pageBinding"):
                    out[p["displayName"]] = json.dumps(p["pageBinding"], sort_keys=True)
            return out
        bb, ba = bindings(base), bindings(PROJ)
        add("R21", "Existing drill-through intact (page bindings and their drill fields)", "PASS" if bb and bb == ba else "FAIL",
            f"baseline: {[(k, json.loads(v)['type'], [x['fieldExpr']['Column']['Property'] for x in json.loads(v).get('parameters', [])]) for k, v in bb.items()] or 'none'}; "
            f"identical now: {bb == ba}")

        # R22 technical keys: every relationship column exists with the same data type
        sys.path.insert(0, q)
        import release_fingerprint as RF              # noqa: E402  (the same parser the fingerprint uses)
        now = RF.snapshot(PROJ)
        keys = sorted({end.strip() for r in snap["relationships"] for end in re.sub(r" \[.*\]$", "", r).split(" -> ")})
        kbad = []
        for k in keys:
            t, c = k.split(".", 1)
            if snap["tables"].get(t, {}).get(c) != now["tables"].get(t, {}).get(c) or c not in now["tables"].get(t, {}):
                kbad.append(k)
        biz = [k for k in keys if not k.split(".", 1)[0].startswith(("LocalDateTable_", "DateTableTemplate_"))]
        add("R22", "Existing technical keys unchanged (every relationship column present with the same data type)", "PASS" if not kbad else "FAIL",
            f"{len(keys)} key columns checked, e.g. {', '.join(biz[:8])}; changed or missing: {kbad or 'none'}")

        # R23 generator contract = the contract the PBIP enforces
        sys.path.insert(0, os.path.join(PROJ, "reporting"))
        from pdc_reporting import contract as C       # noqa: E402  (pure parsing; no third-party import)
        derived = C.derive_from_pbip(glob.glob(os.path.join(PROJ, "*.SemanticModel", "definition"))[0])
        diffs = C.compare(C.load(), derived)
        add("R23", "Generator ingestion contract (reporting/pdc_reporting/contract.json) = contract re-derived from the PBIP Power Query",
            "PASS" if not diffs else "FAIL",
            f"{len(derived['data_export']['columns'])} Data_Export columns, {len(derived['submission_register']['columns'])} register columns, "
            f"{len(derived.get('entity_master', {}))} entity-master queries; differences: {diffs[:10] or 'none'}")

    desktop = [
        ("D01", "Open the PBIP in Power BI Desktop without errors or upgrade prompts"),
        ("D02", "Refresh with a populated W39 data root (pDataRoot) - every query loads, 0 errors"),
        ("D03", "Source_Health page shows every required source connected after refresh"),
        ("D04", "Consolidated W39 values reconcile to the V2.4.1 refresh (visual totals per KPI, consultant, contract)"),
        ("D05", "Consultant Performance Intelligence renders with 'Governance Pending' - no personal score shown"),
        ("D06", "Submission register (Fact_ConsultantSubmission) loads; blank cut-off shown as 'Not Defined - Submission Cut-off Pending'"),
        ("D07", "All 7 pages render; rendered text fits (text-fit items marked REQUIRES DESKTOP VALIDATION)"),
        ("D08", "PDF export of all pages"),
    ]
    for cid, name in desktop:
        add(cid, name, "NOT TESTED", "requires Power BI Desktop on Windows and the populated contract-level sources; not available in this build environment", "desktop")

    static = [c for c in checks if c["area"] == "static"]
    failed = [c for c in static if c["status"] == "FAIL"]
    result = "FAIL" if failed else "PASS"
    res = {"result_static": result, "result_desktop": "NOT TESTED", "baseline": base_label,
           "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "checks": checks}
    json.dump(res, open(os.path.join(out, "v30_regression_results.json"), "w"), indent=1)

    def row(c):
        return f"| {c['id']} | {c['check']} | **{c['status']}** | {str(c['evidence']).replace('|', '/')} |"
    L = ["# Power BI Regression Report - V3.0 Consultant Reporting Package", "",
         f"Baseline: V2.4.1 ({base_label}). Generated by `tools/qa/v30_regression.py`.", "",
         f"**Static result: {result}** ({sum(c['status'] == 'PASS' for c in static)} PASS, {len(failed)} FAIL, "
         f"{sum(c['status'] == 'NOT TESTED' for c in static)} NOT TESTED, {sum(c['status'] == 'DEFERRED' for c in static)} DEFERRED "
         f"of {len(static)} static checks).  ", "**Power BI Desktop result: NOT TESTED** (no Desktop and no populated contract-level sources here).", "",
         "V3.0 adds the consultant reporting generator outside the Power BI project. It writes the files the existing Power Query "
         "already reads (`source\\Consultants\\<consultant>\\Data_Export.csv` and `Submission_Register.csv`), so no page, visual, measure, "
         "relationship, query or theme was changed.", "",
         "## Static checks (decisive)", "", "| # | Check | Result | Evidence |", "|---|---|---|---|"]
    L += [row(c) for c in static]
    L += ["", "## Power BI Desktop checks (kept separate - not run)", "", "| # | Check | Result | Reason |", "|---|---|---|---|"]
    L += [row(c) for c in checks if c["area"] == "desktop"]
    L += ["", "## Machine-readable records in this folder", "",
          "`v30_regression_results.json`, `BEFORE_fingerprint_V2.4.1_*.json`, `AFTER_fingerprint_compare.json`, `fingerprint_compare.md` "
          "(tool text written for V2.4.1; here the before-state is the V2.4.1 commit), `consultant_gate.md`, `protection_check.md`, "
          "`m_lint.json`, `portability_check.json`, `release_schema_validation.json`, `release_semantic_validation.json`, "
          "`regression_check_vs_V2.4.1.json`, `format_property_check.txt`, `VISUAL_GEOMETRY_AUDIT_V3.0.json`, `layout_check.json`."]
    open(os.path.join(out, "POWERBI_REGRESSION_REPORT_V3.0.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    # the QA tools record the folders they ran on; replace this machine's absolute folders by labels (portable records)
    for fn in sorted(os.listdir(out)):
        fp = os.path.join(out, fn)
        if os.path.isfile(fp) and fn.endswith((".json", ".md", ".txt")):
            t = open(fp, encoding="utf-8").read()
            u = t.replace(base, "<baseline V2.4.1>").replace(PROJ, "<project>")
            if u != t:
                open(fp, "w", encoding="utf-8").write(u)
    print(f"V3.0 POWER BI REGRESSION (static): {result}")
    for c in static:
        print(f"  {c['status']:<10} {c['id']} {c['check']}")
    print("  Power BI Desktop checks: NOT TESTED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
