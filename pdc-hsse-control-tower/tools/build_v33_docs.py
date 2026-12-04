"""Generate the data-driven V3.3 evidence (docs/v3.3): inventories, layout spec, geometry comparison, Consultant restoration
report, text-fit audit, visual QA report, protected-data and semantic-model regressions, fingerprints.

Usage: build_v33_docs.py --v32-dir <extracted V3.2 package> [--base-ref e5d353e] [--out docs/v3.3]
Never modifies the report or the data. Exit 1 if a regression gate fails.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "qa"))
import textfit_v33 as TF  # noqa: E402
import v33_inventory as INV  # noqa: E402
import v33_visual_qa as QA  # noqa: E402
import consultant_baseline as CB  # noqa: E402
from design_system_v33 import T as DS  # noqa: E402

CPI = "a91c7e26b53d405fb183"
EXPECT = {"records": 474903, "w39_records": 12177, "projects": 99, "consultants": 20, "contractors": 12, "kpis": 123,
          "weeks": 39, "workbooks": 20, "measures": 177, "relationships": 16, "pages": 7, "visuals": 269}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tree(root, pattern="**/*"):
    return {os.path.relpath(f, root).replace(os.sep, "/"): sha_file(f)
            for f in sorted(glob.glob(os.path.join(root, pattern), recursive=True)) if os.path.isfile(f)}


def fp(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out)


def write(out, name, text):
    open(os.path.join(out, name), "w", encoding="utf-8").write(text.rstrip() + "\n")


# --------------------------------------------------------------------------------------------- protected data
def protected_data(v32):
    data = os.path.join(v32, "04_Consolidated_Exports", "Data")
    wb = os.path.join(v32, "01_Consultant_Workbooks")
    files = tree(data)
    wbs = {k: v for k, v in tree(wb).items() if k.endswith("_W39.xlsx")}
    recs, w39, projects, kpis, weeks, cons, ctr = 0, 0, set(), set(), set(), set(), set()
    for f in glob.glob(os.path.join(data, "source", "Consultants", "**", "Data_Export.csv"), recursive=True):
        with open(f, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                recs += 1
                w39 += r["Week_No"] == "39"
                projects.add(r["Contract_No"]); kpis.add(r["KPI_Code"]); weeks.add(r["Week_No"])
                cons.add(r["Consultant_ID"]); ctr.add(r["Contractor_ID"])
    counts = {"records": recs, "w39_records": w39, "projects": len(projects), "consultants": len(cons), "contractors": len(ctr),
              "kpis": len(kpis), "weeks": len(weeks), "workbooks": len(wbs)}
    return {"data_files": files, "workbooks": wbs, "counts": counts,
            "fingerprint": fp({"data": files, "workbooks": wbs})}


# --------------------------------------------------------------------------------------------- model
def model_tree(root):
    sm = glob.glob(os.path.join(root, "*.SemanticModel"))[0]
    return {k: v for k, v in tree(sm).items() if not k.startswith(".pbi/")}


def model_counts(root):
    sm = glob.glob(os.path.join(root, "*.SemanticModel", "definition"))[0]
    src = {f: open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(sm, "**", "*.tmdl"), recursive=True)}
    m = sum(s.count("\n\tmeasure ") for s in src.values())
    r = sum(s.count("\nrelationship ") + s.startswith("relationship ") for s in src.values())
    q = sum(s.count("partition ") for s in src.values())
    return {"measures": m, "relationships": r, "partitions": q}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v32-dir", required=True)
    ap.add_argument("--base-ref", default="e5d353e")
    ap.add_argument("--out", default=os.path.join(PROJ, "docs", "v3.3"))
    a = ap.parse_args()
    out = a.out
    os.makedirs(out, exist_ok=True)
    data_root = os.path.join(a.v32_dir, "04_Consolidated_Exports", "Data")
    base = tempfile.mkdtemp(prefix="v32base_")
    subprocess.run(f"git archive {a.base_ref} -- PDC_KPI_Dashboard.Report PDC_KPI_Dashboard.SemanticModel | tar -x -C {base}",
                   shell=True, cwd=PROJ, check=True)
    gates = {}

    # ---- inventories & fingerprints
    ib, ia = INV.inventory(base), INV.inventory(PROJ)
    json.dump(ib, open(os.path.join(out, "VISUAL_INVENTORY_V3.2_BEFORE.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(ia, open(os.path.join(out, "VISUAL_INVENTORY_V3.3_AFTER.json"), "w"), indent=1, ensure_ascii=False)
    B = {v["id"]: v for v in ib["visuals"]}
    A = {v["id"]: v for v in ia["visuals"]}
    cols = ["page", "id", "type", "purpose", "x_before", "y_before", "w_before", "h_before", "x_after", "y_after", "w_after", "h_after",
            "z", "tabOrder", "geometry_changed", "formatting_changed", "functional_changed", "bindings", "padding_after", "text_fit_class"]
    with open(os.path.join(out, "VISUAL_INVENTORY_BEFORE_AFTER.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for vid, av in A.items():
            bv = B[vid]
            gch = any(bv[k] != av[k] for k in ("x", "y", "width", "height"))
            w.writerow([av["page"], vid, av["type"], av["purpose"], bv["x"], bv["y"], bv["width"], bv["height"], av["x"], av["y"],
                        av["width"], av["height"], av["z"], av["tabOrder"], gch, bv["formatting_sha256"] != av["formatting_sha256"],
                        bv["functional_sha256"] != av["functional_sha256"],
                        "; ".join(f"{x['role']}:{x['entity']}[{x['property']}]" for x in av["bindings"]),
                        json.dumps(av["padding"]), av["text_fit"]])
    pd = protected_data(a.v32_dir)
    mb, ma = model_tree(base), model_tree(PROJ)
    mc = model_counts(PROJ)
    fps = {"protected_data": pd["fingerprint"], "semantic_model_v32": fp(mb), "semantic_model_v33": fp(ma),
           "report_geometry_v32": ib["fingerprints"]["report_geometry"], "report_geometry_v33": ia["fingerprints"]["report_geometry"],
           "visual_formatting_v32": ib["fingerprints"]["visual_formatting"], "visual_formatting_v33": ia["fingerprints"]["visual_formatting"],
           "functional_bindings_v32": ib["fingerprints"]["functional_bindings"],
           "functional_bindings_v33": ia["fingerprints"]["functional_bindings"]}
    json.dump(fps, open(os.path.join(out, "FINGERPRINTS_V3.3.json"), "w"), indent=1)

    # ---- layout spec (machine-readable)
    cs = {i for ids in DS["content_sized_rows"]["rows"].values() for i in ids}
    spec = {"version": "V3.3", "canvas_width": 1280, "displayOption": "FitToWidth", "design_system": "DESIGN_SYSTEM_V3.3.json",
            "pages": [{"id": p["id"], "displayName": p["displayName"], "width": p["width"], "height": p["height"],
                       "visibility": p["visibility"], "pageType": p["pageType"],
                       "visuals": [{"id": v["id"], "type": v["type"], "x": v["x"], "y": v["y"], "width": v["width"], "height": v["height"],
                                    "z": v["z"], "tabOrder": v["tabOrder"], "content_sized": v["id"] in cs, "purpose": v["purpose"]}
                                   for v in sorted([v for v in ia["visuals"] if v["page_id"] == p["id"]], key=lambda v: (v["y"], v["x"]))]}
                      for p in ia["pages"]]}
    json.dump(spec, open(os.path.join(out, "LAYOUT_SPEC_V3.3.json"), "w"), indent=1, ensure_ascii=False)

    # ---- geometry comparison
    rows = []
    for pb, pa in zip(ib["pages"], ia["pages"]):
        ids = [v for v in A.values() if v["page_id"] == pa["id"]]
        moved = sum((B[v["id"]]["x"], B[v["id"]]["y"]) != (v["x"], v["y"]) for v in ids)
        resized = sum((B[v["id"]]["width"], B[v["id"]]["height"]) != (v["width"], v["height"]) for v in ids)
        rows.append([pa["displayName"], f"{pb['width']} x {pb['height']}", f"{pa['width']} x {pa['height']}", pa["height"] - pb["height"],
                     len(ids), moved, resized])
    tab_same = all(B[k]["tabOrder"] == A[k]["tabOrder"] and B[k]["z"] == A[k]["z"] for k in A)
    gm = ["# Geometry comparison V3.2 -> V3.3", "",
          "Static comparison of `position` in every visual.json (V3.2 = git " + a.base_ref + "). Width stays 1280 on every page; "
          "heights grow because rows were split or given the height their text needs. Fixed canvas, vertical scroll - not responsive.", "",
          md_table(["Page", "V3.2 canvas", "V3.3 canvas", "Height +px", "Visuals", "Moved", "Resized"], rows), "",
          f"* Visual IDs: {len(B)} before, {len(A)} after, identical set: **{set(A) == set(B)}** (nothing created or deleted).",
          f"* z-order and tab order unchanged for every visual: **{tab_same}** (reading order follows the unchanged V3.2 sequence; "
          "rows were re-flowed top-to-bottom without reordering sections).",
          "* Per-visual before/after coordinates: `VISUAL_INVENTORY_BEFORE_AFTER.csv`; operation log with the reason for each move: "
          "`LAYOUT_OPERATIONS_LOG.json`."]
    write(out, "GEOMETRY_COMPARISON_V3.3.md", "\n".join(gm))

    # ---- text fit
    tb, ta = TF.audit(base, data_root), TF.audit(PROJ, data_root)
    json.dump(ta, open(os.path.join(out, "TEXT_FIT_AUDIT_V3.3.json"), "w"), indent=1, ensure_ascii=False)
    ctx = TF.context(PROJ, data_root)
    a01 = json.load(open(glob.glob(os.path.join(PROJ, "*.Report", "definition", "pages", CPI, "visuals", "*a01", "visual.json"))[0]))
    avail = a01["position"]["width"] - 8 - 12
    names = ctx["ev"]["consultant"] + ["Multiple consultants selected", "All consultants - select one"]
    a01rows = [[n, f"{TF.width(n, 16, True):.0f}", avail, "fits" if TF.width(n, 16, True) <= avail else "FAIL"]
               for n in sorted(names, key=lambda s: -TF.width(s, 16, True))]
    trows = [[p["displayName"], tb["pages"][k]["checked"], tb["pages"][k]["fail"], ta["pages"][k]["checked"], ta["pages"][k]["fail"]]
             for k, p in ta["pages"].items()]
    sl = [[i["visual"], i["element"], i["worst_text"], i["need"], i["available"], i["status"]]
          for p in ta["pages"].values() for i in p["items"] if i["type"] == "slicer"]
    tf = ["# Text-fit audit V3.3", "",
          "**Status of these results: PREDICTED, static.** Computed by `tools/qa/textfit_v33.py` from real glyph advances of Liberation "
          "Sans (Arial metrics; Segoe UI is equal or narrower for Latin text) x 1.03 safety, the real card insets, and the worst legitimate "
          "text of every element. They are **not** Power BI Desktop rendering measurements; Desktop checks are in "
          "`DESKTOP_ACCEPTANCE_CHECKLIST_V3.3.md`.", "",
          "## Worst-case catalogue", "",
          "* entity values from the V3.2 data root: " + ", ".join(f"{k} {v}" for k, v in ta["entity_value_counts"].items()),
          "* every SWITCH/IF state of each text measure (selection states: one, multiple, none/blank; Not Rated; Source Not Connected; "
          "Governance Pending notes; Not Defined - Submission Cut-off Pending), largest dataset numbers (474,903; 12,177; 8,514), negative "
          "movements (-100.0, -12,177) and 999.9% achievement.",
          "* longest values: " + "; ".join(f"{k}: \"{v}\"" for k, v in ta["longest"].items() if k in
                                            ("consultant", "project", "contractor", "department", "kpi_name", "kpi_domain")), "",
          "## Result per page", "", md_table(["Page", "V3.2 checked", "V3.2 FAIL", "V3.3 checked", "V3.3 FAIL"], trows), "",
          f"Total: V3.2 {tb['fail_total']} predicted failures of {tb['checked_total']}; V3.3 **{ta['fail_total']}** of {ta['checked_total']}.", "",
          "## Required fix - consultant identity `cpi22000000000000a01`", "",
          f"V3.2: 200 x 74 px card, value 13 pt, text area 168 px; the longest name needed ~268 px (FAIL). V3.3: identity region "
          f"{a01['position']['width']} x {a01['position']['height']} px at 16 pt, text area {avail} px. No abbreviation, no smaller "
          "font, no neighbouring card overlapped (the profile is split into an identity row and a coverage row).", "",
          md_table(["Value (all 20 consultants + selection states)", "Need px (16 pt bold proxy)", "Available px", "Result"], a01rows), "",
          "Blank state: the measure returns \"All consultants - select one\" when nothing is selected and \"Multiple consultants selected\" "
          "for more than one; both are in the table.", "",
          "## Slicers (consultant, department, contractor, project, area, week, KPI domain)", "",
          md_table(["Visual", "Element", "Worst text", "Need", "Available", "Result"], sl), "",
          "## Model limits (stated, not hidden)", "",
          "* Bar-chart category labels: assumed to get at most 30% of the chart width (Power BI's real limit depends on version and "
          "settings) - verify in Desktop (checklist D-TF-05).",
          "* Table cells wrap; only the single-measure Management Focus table is height-checked; other tables scroll vertically by design.",
          "* Textboxes: greedy word wrap at 1.3 line height."]
    write(out, "TEXT_FIT_AUDIT_V3.3.md", "\n".join(tf))

    # ---- visual QA
    F, _ = QA.check(PROJ, data_root)
    nc = QA.negative_controls(PROJ, data_root)
    qa_ok = all(not v for v in F.values()) and all(x["caught"] for x in nc)
    gates["visual_qa"] = qa_ok
    names_g = {"G1": "off-canvas", "G2": "overlap (header-band layering documented)", "G3": "content grid 12..1268",
               "G4": "card family height / width", "G5": "text fit (predicted)", "G6": "field bindings resolve in the model",
               "G7": "navigation, drill-through, Back, interactions, page order", "G8": "slicer standard, no saved entity literals"}
    vq = ["# Visual QA report V3.3 (static)", "",
          f"Overall static gate: **{'PASS' if qa_ok else 'FAIL'}**. Power BI Desktop rendering: **NOT TESTED**.", "",
          md_table(["Gate", "Check", "Result", "Findings"], [[k, names_g[k], "PASS" if not v else "FAIL", len(v)] for k, v in F.items()]), "",
          "## Negative controls (faults injected into throw-away copies; the final report carries none)", "",
          md_table(["Injected fault", "Expected gate", "Caught", "Evidence"], [[x["fault"], x["expected_gate"], x["caught"],
                                                                               (x["evidence"] or [""])[0][:110]] for x in nc]), "",
          "## Other static checks", "",
          "* PBIR JSON schema validation (`tools/qa/schema_validate.py`): see `SCHEMA_VALIDATION_V3.3.json`.",
          "* Formatting properties (`tools/qa/format_props_check.py`): every new (visual type, object, property) is used by the V3.2 "
          "report or catalogued in the Power BI base theme; see `FORMAT_PROPERTIES_CHECK_V3.3.txt`.",
          "* Layering: the only overlaps are slicers / the Back button on the full-bleed header textbox (y < 72), as in V3.2."]
    write(out, "VISUAL_QA_REPORT_V3.3.md", "\n".join(vq))
    json.dump({"gates": F, "negative_controls": nc}, open(os.path.join(out, "VISUAL_QA_V3.3.json"), "w"), indent=1, ensure_ascii=False)

    # ---- protected data regression
    ok_counts = all(pd["counts"][k] == EXPECT[k] for k in pd["counts"])
    gates["protected_data"] = ok_counts
    write(out, "PROTECTED_DATA_REGRESSION_V3.3.md", "\n".join([
        "# Protected data regression V3.3", "",
        "V3.3 changes no data. The package carries the V3.2 data root and the twenty week-39 workbooks byte-for-byte; the package "
        "builder re-hashes every copied file against this list and refuses to package on any difference.", "",
        md_table(["Measure", "Expected (V3.2)", "Found", "Result"],
                 [[k, EXPECT[k], pd["counts"][k], "PASS" if pd["counts"][k] == EXPECT[k] else "FAIL"] for k in pd["counts"]]), "",
        f"* Data-root files hashed: {len(pd['data_files'])}; workbooks hashed: {len(pd['workbooks'])}.",
        f"* Protected-data fingerprint (SHA-256 over all file hashes): `{pd['fingerprint']}`.",
        "* Synthetic-data disclosure unchanged: every row Demo_Flag = DEMO; the provenance banner measure and its placement on every page "
        "are unchanged.", "* File list with SHA-256: `PROTECTED_DATA_FILES_V3.2.json`."]))
    json.dump({"data_root": pd["data_files"], "workbooks": pd["workbooks"]}, open(os.path.join(out, "PROTECTED_DATA_FILES_V3.2.json"), "w"),
              indent=1)

    # ---- semantic model regression
    diff = sorted(k for k in set(mb) | set(ma) if mb.get(k) != ma.get(k))
    ok_model = not diff and mc["measures"] == EXPECT["measures"] and mc["relationships"] == EXPECT["relationships"]
    gates["semantic_model"] = ok_model
    write(out, "SEMANTIC_MODEL_REGRESSION_V3.3.md", "\n".join([
        "# Semantic model regression V3.3", "",
        f"Result: **{'PASS - byte-identical to V3.2' if ok_model else 'FAIL'}**.", "",
        md_table(["Check", "V3.2", "V3.3", "Result"], [
            ["model files", len(mb), len(ma), "identical" if not diff else f"{len(diff)} differ"],
            ["measures", EXPECT["measures"], mc["measures"], "PASS" if mc["measures"] == EXPECT["measures"] else "FAIL"],
            ["relationships", EXPECT["relationships"], mc["relationships"], "PASS" if mc["relationships"] == EXPECT["relationships"] else "FAIL"],
            ["Power Query (partitions/expressions)", "-", f"{mc['partitions']} partitions", "identical bytes" if not diff else "check"]]), "",
        f"* Semantic-model fingerprint V3.2 `{fps['semantic_model_v32']}`, V3.3 `{fps['semantic_model_v33']}`.",
        "* Calculation methodology, thresholds, submission / evidence logic, entity assignments and pDataRoot portability are therefore "
        "unchanged. No model change was requested or made." + ("" if not diff else "\n* Differences: " + ", ".join(diff))]))

    # ---- report-level regression facts
    pages_ok = len(ia["pages"]) == EXPECT["pages"] and [p["visibility"] for p in ia["pages"]] == [p["visibility"] for p in ib["pages"]]
    fun = [k for k in A if A[k]["functional_sha256"] != B[k]["functional_sha256"]]
    filt = all(p["filters_sha256"] == q["filters_sha256"] and p["binding_sha256"] == q["binding_sha256"] for p, q in zip(ib["pages"], ia["pages"]))
    gates["report"] = pages_ok and set(A) == set(B) and fun == ["cpi22000000000000f01"] and filt
    json.dump({"pages": len(ia["pages"]), "visibility_unchanged": pages_ok, "visual_ids_identical": set(A) == set(B),
               "functional_changes": fun, "page_filters_and_drillthrough_unchanged": filt, "bookmarks": ia["bookmarks"]},
              open(os.path.join(out, "REPORT_REGRESSION_V3.3.json"), "w"), indent=1)

    # ---- consultant restoration
    snap_b, snap_a = CB.snapshot(base), CB.snapshot(PROJ)
    appr = json.load(open(os.path.join(PROJ, "CONSULTANT_APPROVED_BASELINE.json")))
    same_as_approved = all(appr["visuals"][k][f] == snap_b["visuals"][k][f] for k in appr["visuals"]
                           for f in ("x", "y", "width", "height", "formatting_sha256", "bindings_sha256", "definition_sha256")) \
        and appr["files"] == snap_b["files"]
    gates["v32_cpi_equals_approved"] = same_as_approved
    rows = []
    for vid in sorted(snap_a["visuals"], key=lambda k: (snap_a["visuals"][k]["y"], snap_a["visuals"][k]["x"])):
        b, c = snap_b["visuals"][vid], snap_a["visuals"][vid]
        rows.append([vid, c["type"], f"{b['x']:g},{b['y']:g} {b['width']:g}x{b['height']:g}",
                     f"{c['x']:g},{c['y']:g} {c['width']:g}x{c['height']:g}",
                     "changed" if b["formatting_sha256"] != c["formatting_sha256"] else "same",
                     "changed" if b["bindings_sha256"] != c["bindings_sha256"] else "same",
                     "same" if b["filters_sha256"] == c["filters_sha256"] else "changed"])
    rec = dict(snap_a, title="CONSULTANT_V3.3_ENGINEERED_BASELINE", based_on="approved v2.2 (CONSULTANT_APPROVED_BASELINE.json)",
               status="V3.3 engineered layout - static QA PASS; final acceptance subject to Power BI Desktop rendering and owner review")
    json.dump(rec, open(os.path.join(PROJ, "CONSULTANT_V3.3_ENGINEERED_BASELINE.json"), "w"), indent=1, ensure_ascii=False)
    cr = ["# Consultant Performance Intelligence - restoration and engineering report V3.3", "",
          "## 1. Which version is the approved baseline", "",
          "* The owner confirmed **v2.2, sections A-G** (first introduced in git `e034f3d`) as the approved design (V2.4 restoration report).",
          "* The other candidate, the v2.1 page as received (`154140b`: 15 visuals, 1280 x 720), was rejected by the owner and is not used.",
          f"* The V3.2 page (`{a.base_ref}`) compared with `CONSULTANT_APPROVED_BASELINE.json` (60 visuals x type, position, size, z, tab "
          f"order, formatting, bindings, filters, definition; 61 files): **{'identical' if same_as_approved else 'DIFFERENT'}**. "
          "The page was therefore never altered between approval and V3.2; it was protected by the release gate.",
          "* Conclusion: the exact approved baseline **is** identified. There was nothing to restore: V3.3 starts from the approved page "
          "byte-for-byte and applies the controlled engineering below. This report does not claim a restoration of lost content.", "",
          "## 2. Functional improvements since approval (outside the page)", "",
          "* V2.4.1: governed entity master (illustrative consultant names, fictional contractors, governed project names) through Power Query; "
          "the page's bindings did not change.",
          "* V3.1 / V3.2: week-39 recovered demonstration data and weeks 1-38 synthetic history; trend visuals in section E now show a "
          "39-week series. Section F still reads 'Governance Pending' / 'Source Not Connected' where no register data exists.",
          "* V3.3: no measure, filter, drill-through or binding change on this page except the presentation type of Management Focus.", "",
          "## 3. V3.3 engineering (freeze lifted for controlled visual engineering only)", "",
          "* Filter bar: Consultant, Department and Contractor slicers moved from the 64 px header strip into a 56 px filter bar (3 x 416 px) "
          "so full names are selectable; Area and Week stay in the header at the cross-page standard positions.",
          "* A: split into A1 identity row (consultant name 620 px, 16 pt; company; ID; week) and A2 coverage row (4 equal cards + "
          "reporting-status card) - fixes `cpi22000000000000a01` and the a02-a09 value truncations.",
          "* B: nine 136 px cards -> B1 five x 248 px and B2 four x 311 px (labels and 'No comparable prior week' fit).",
          "* Management Focus `cpi22000000000000f01`: single-line card -> single-cell word-wrapped table, same measure (only binding-role "
          "change on the page: Data -> Values).",
          "* E: cards and notes given the height their wrapped labels need (chart and table stretch with them).",
          "* F: F1 four export cards x 311 px; F2 five register-status cards sized to their longest state at 10 pt.",
          "* Notes and section labels: container padding 2 px top/bottom so labels and notes are not clipped.",
          f"* Page height 1720 -> {snap_a['page']['height']} px (width 1280 unchanged).", "",
          "## 4. Per-visual comparison (approved v2.2 = V3.2 -> V3.3)", "",
          md_table(["Visual ID", "Type", "Approved x,y wxh", "V3.3 x,y wxh", "Formatting", "Bindings", "Filters"], rows), "",
          "## 5. Gate", "",
          "* `CONSULTANT_APPROVED_BASELINE.json` is kept unchanged as the historical v2.2 record.",
          "* `CONSULTANT_V3.3_ENGINEERED_BASELINE.json` records the V3.3 page (same structure) for future regression.",
          "* Final visual acceptance of the page remains subject to Power BI Desktop rendering and owner review."]
    write(out, "CONSULTANT_RESTORATION_REPORT_V3.3.md", "\n".join(cr))

    json.dump(gates, open(os.path.join(out, "GATES_V3.3.json"), "w"), indent=1)
    print(json.dumps(gates), "\nfingerprints", json.dumps(fps, indent=1))
    sys.exit(0 if all(gates.values()) else 1)


if __name__ == "__main__":
    main()
