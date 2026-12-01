"""Render docs/04_QA_Report.md matrix section from docs/qa/validation_report.json (prints a markdown table)."""
import json, sys
d = json.load(open(sys.argv[1]))
print("| ID | Category | Test | Method | Status | Evidence |"); print("|---|---|---|---|---|---|")
for m in d["matrix"]:
    print(f"| {m['id']} | {m['category']} | {m['test']} | {m['method']} | **{m['status']}** | {m['evidence'].replace('|','/')} |")
