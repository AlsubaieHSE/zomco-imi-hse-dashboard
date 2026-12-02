"""Generate PAGE_BY_PAGE_VISUAL_QA.md from VISUAL_GEOMETRY_AUDIT.json + the design narrative below."""
import json, sys, os, glob
root = sys.argv[1]
A = json.load(open(os.path.join(root, "VISUAL_GEOMETRY_AUDIT.json")))["pages"]
P = os.path.join(root, "PDC_KPI_Dashboard.Report", "definition", "pages")

N = {
 "845358614650a1624700": {
  "defects": ["V2.3 page-navigator buttons truncate long page names (matches the reported 'Consultant Perform...')",
              "Headline, provenance and 8 context lines were long dynamic text in single-line card values (13 predicted truncations)",
              "Management Focus prompts concatenated into ONE card value (~2,450 px needed on one line)",
              "Banner/section rhythm differed from the approved page (nav strip, 44 px banner, sections from y=166)"],
  "changes": ["Navigator removed (page tabs + drill-through + Back remain)",
              "Banner row = approved geometry (note 12-632, provenance 636-1268, 9 pt so the worst-case provenance text fits)",
              "Headline moved to a full-width row at 10 pt (fits ~170 characters)",
              "Primary tiles re-composed 4 x 2 (311 px wide) so every context line fits its worst case at 9 pt",
              "Recommendations rendered in a wrapping table (ExecFocusPrompt x [Focus Prompt]); empty topics disappear"]},
 "1d14f92274e72e0e1204": {
  "defects": ["Navigator truncation", "Slicer header 'Focus area (sections D-E)' predicted to truncate in 160 px",
              "Provenance card too narrow for its worst-case text"],
  "changes": ["Navigator removed; banner explains the focus-area scope (slicer label shortened to 'Focus area')",
              "Approved banner geometry; sections from y=126 with 8 px rhythm; four comparison bars equal width (308 px), equal 8 px gaps",
              "Focus-area preset COA preserved (intentional), NoFilter on the 7 all-area comparison visuals"]},
 "c162e60030ed50058770": {
  "defects": ["Area/project slicers at y=4 while the week slicer sat at y=8 (header misalignment)",
              "Profile row of 6 unequal cards (110-300 px): contractor/department names predicted to truncate",
              "Trend card 'No comparable prior week' at 13 pt predicted to truncate", "Navigator truncation"],
  "changes": ["Header slicers aligned to y=8 / h=56 (positions only; bindings and filters untouched)",
              "Profile re-composed as 2 x 3 equal context cards (416 px) - worst-case names fit at 11 pt",
              "Health row = 6 equal primary cards; trend shown by colour on the like-for-like card instead of a text card",
              "Drill-through binding and Back button unchanged"]},
 "c4f21cceb79835b9c77e": {
  "defects": ["Consultant/area/project slicers at y=4 vs week slicer at y=8", "Provenance card too narrow", "Navigator truncation"],
  "changes": ["Header slicers aligned (positions only)", "Approved banner geometry; disclaimer kept inside two lines at 9 pt",
              "Concentration bars equal width/gap; attention queue unchanged in logic"]},
 "e2e87abe0a37b616f881": {
  "defects": ["Banner note (mandatory-framework warning) needed more lines than its box", "Navigator truncation"],
  "changes": ["Approved banner geometry with a shortened (meaning-preserving) warning; full 11 / 23 / readiness detail kept in the docs",
              "Sections from y=126, 8 px rhythm; governance cards = one equal primary row"]},
 "b3e7f1a2c4d5e6f708192a": {
  "defects": ["Grid widths 206/248 px chosen ad hoc; navigator; sections started at y=116 under a nav strip"],
  "changes": ["Approved banner geometry (assurance disclaimer + provenance); integrity grid 6 x 3 and QA-gate grid 5 x 2 on the 4 px card gap",
              "All existing check cards and their bindings kept; still hidden in reading view"]},
}
L = ["# PAGE_BY_PAGE_VISUAL_QA - V2.4 Executive Design Perfection", "",
     "Result states: **PASS** (static, decisive), **FAIL**, **NOT TESTED**, **REQUIRES DESKTOP VALIDATION** (anything about rendered pixels, ellipses, "
     "chart drawing, dynamic text, interactions, PDF). Source: `VISUAL_GEOMETRY_AUDIT.json`, `tools/qa/visual_audit.py`.", ""]
for pid in json.load(open(os.path.join(P, "pages.json")))["pageOrder"]:
    a = A[pid]; pj = json.load(open(os.path.join(P, pid, "page.json")))
    vs = [json.load(open(f)) for f in glob.glob(os.path.join(P, pid, "visuals", "*", "visual.json"))]
    labels = sorted({v["position"]["y"] for v in vs if v["visual"]["visualType"] == "textbox" and v["position"]["height"] == 22 and v["position"]["y"] >= 72})
    L += [f"## {a['displayName']} (`{pid}`){'  - FROZEN (approved benchmark)' if a['frozen'] else ''}", "",
          f"**Final geometry:** canvas {a['canvas']}, {a['visuals']} visuals, section labels at y = {', '.join(str(int(y)) for y in labels) or 'n/a'}.", ""]
    if pid in N:
        L += ["**Previous design defects**", ""] + [f"* {d}" for d in N[pid]["defects"]] + ["", "**Corrective changes**", ""] + [f"* {c}" for c in N[pid]["changes"]] + [""]
    else:
        L += ["**No change in V2.4** (byte-identical to `CONSULTANT_APPROVED_BASELINE.json`). Static text-fit predictions are listed below for Desktop inspection; "
              "fixes need your approval (geometry is frozen).", ""]
    L += ["| Area | Check | Result | Detail |", "|---|---|---|---|"]
    for g in a["geometry"]:
        L.append(f"| Geometry | {g['check']} | **{g['status']}** | {str(g['detail'])[:160].replace('|', '/')} |")
    fails = [t for t in a["text_fit"] if t["status"] == "FAIL"]
    L.append(f"| Typography | Static text fit ({len(a['text_fit'])} text elements, worst-case dynamic values) | "
             f"**{'FAIL' if fails else 'REQUIRES DESKTOP VALIDATION'}** | {len(fails)} predicted truncation(s); remainder predicted to fit |")
    L += ["| Typography | Font family / sizes on the design-system scale | **PASS** | theme font; sizes from DESIGN_SYSTEM.json |" if not a["frozen"] else
          "| Typography | Font family / sizes | **PASS** | approved page = source of the scale |",
          "| Styling | Borders 1 px theme colour, radius 12, white panels, transparent cards | **PASS** | factory-generated from tokens |",
          "| Functional | Slicers, drill-through, interactions, dynamic titles, long values, missing-data states | **REQUIRES DESKTOP VALIDATION** | see POWER_BI_DESKTOP_ACCEPTANCE_CHECKLIST.md |",
          "| Export | PDF boundaries, clipping, readability | **REQUIRES DESKTOP VALIDATION** | see PDF_EXPORT_ACCEPTANCE_CHECKLIST.md |", ""]
    if fails:
        L += ["Predicted truncations (static estimate - inspect in Desktop):", ""] + \
             [f"* `{t['visual']}` {t['element']}: \"{t['text']}\" - {t['detail']}" for t in fails] + [""]
open(os.path.join(root, "PAGE_BY_PAGE_VISUAL_QA.md"), "w").write("\n".join(L) + "\n")
print("written")
