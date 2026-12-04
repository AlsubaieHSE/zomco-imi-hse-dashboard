"""Command line: python -m pdc_reporting <command> ...  (run from the folder that contains 'pdc_reporting').

  inventory    --data-root D [--master M] [--routing R] --out O        source inventory + missing-input list
  master-check --master M --out O [--week-no 39]                       governed master integrity + workbook name preview
  build        --data-root D --week 202639 --out O [options]          freeze + workbooks + read-back (+ reconciliation)
  consolidate  --data-root D --returned R --week 202640 --out O [--issue-log L] [--receipt-log L]
  template     --out O [--data-root D]                                 the reusable master template only
  routing-draft --data-root D --out O                                  DRAFT KPI input routing for P&TS approval
  selftest     --out O [--no-libreoffice]                              full self-test on the synthetic fixture
Exit codes: 0 = success / PASS, 1 = completed with FAIL findings, 2 = refused (missing or invalid input).
"""
import argparse
import os
import sys

from . import VERSION, contract as C, inventory as INV, kpis as K, mastercheck, model, pipeline, selftest, textio, workbook as WB


def _p(*a, **k):
    print(*a, **k, flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pdc_reporting", description=f"PDC consultant reporting generator {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("inventory")
    s.add_argument("--data-root", required=True)
    s.add_argument("--master")
    s.add_argument("--routing")
    s.add_argument("--out", required=True)
    s = sub.add_parser("master-check")
    s.add_argument("--master", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--week-no", type=int, default=39)
    s = sub.add_parser("build")
    s.add_argument("--data-root", required=True)
    s.add_argument("--week", type=int, required=True, help="Week_Key = year*100 + week, e.g. 202639")
    s.add_argument("--out", required=True)
    s.add_argument("--export-names", choices=["governed", "source"], default="governed")
    s.add_argument("--master")
    s.add_argument("--routing")
    s.add_argument("--structure-week", type=int)
    s.add_argument("--evidence-slots", type=int, default=10)
    s = sub.add_parser("consolidate")
    s.add_argument("--data-root", required=True)
    s.add_argument("--returned", required=True)
    s.add_argument("--week", type=int, required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--issue-log")
    s.add_argument("--receipt-log")
    s = sub.add_parser("template")
    s.add_argument("--out", required=True)
    s.add_argument("--data-root")
    s = sub.add_parser("routing-draft")
    s.add_argument("--data-root", required=True)
    s.add_argument("--out", required=True)
    s = sub.add_parser("selftest")
    s.add_argument("--out", required=True)
    s.add_argument("--no-libreoffice", action="store_true")
    a = ap.parse_args(argv)
    contract = C.load()
    try:
        if a.cmd == "inventory":
            inv = INV.inventory(a.data_root, contract, a.master, a.routing)
            os.makedirs(a.out, exist_ok=True)
            from . import reports
            textio.write_json(os.path.join(a.out, "source_inventory.json"), inv)
            textio.write_text(os.path.join(a.out, "SOURCE_INVENTORY.md"), reports.inventory_md(inv))
            textio.write_text(os.path.join(a.out, "MISSING_INPUTS.md"), "# Missing inputs\n\n" + INV.missing_inputs_markdown(inv))
            _p(f"blocking inputs: {len(inv['blocking'])}" + (": " + "; ".join(inv["blocking"]) if inv["blocking"] else ""))
            return 2 if inv["blocking"] else 0
        if a.cmd == "master-check":
            res = mastercheck.check(a.master, contract, a.week_no)
            os.makedirs(a.out, exist_ok=True)
            textio.write_json(os.path.join(a.out, "master_check.json"), res)
            textio.write_text(os.path.join(a.out, "MASTER_CHECK.md"), mastercheck.to_md(res, a.week_no))
            _p(f"master check: {res['result']}")
            return 1 if res["result"] == "FAIL" else 0
        if a.cmd == "build":
            res = pipeline.build(a.data_root, a.week, a.out, a.export_names, a.master, a.routing, a.structure_week,
                                 contract=contract, evidence_slots_per_project=a.evidence_slots)
            _p(f"week {a.week} ({res['mode']}): {len(res['workbooks'])} workbook(s); QA {res['qa_result']}; freeze {res['freeze']}; "
               f"reconciliation {res['reconciliation']}")
            return 0 if res["qa_result"] == "PASS" else 1
        if a.cmd == "consolidate":
            res = pipeline.consolidate(a.data_root, a.returned, a.week, a.out, a.issue_log, a.receipt_log, contract)
            _p(f"week {a.week}: consolidated {len(res['consolidated'])}, rejected {len(res['rejected'])}; result {res['result']}")
            for r in res["rejected"]:
                _p(f"  rejected {r['file']}: {'; '.join(r['errors'])[:300]}")
            return 0 if res["result"] != "FAIL" else 1
        if a.cmd == "template":
            kcat = cal = None
            if a.data_root:
                kcat = K.load(a.data_root, contract)
                from . import sources
                cal, _ = sources.read_calendar(a.data_root, contract)
            os.makedirs(a.out, exist_ok=True)
            path = os.path.join(a.out, pipeline.TEMPLATE_FILE)
            WB.write(model.template_spec(contract, None, kcat, cal), path)
            _p(f"template written: {pipeline.TEMPLATE_FILE}")
            return 0
        if a.cmd == "routing-draft":
            kcat = K.load(a.data_root, contract)
            if not kcat.available:
                _p("KPI master not found or invalid - no draft written")
                return 2
            header, rows = K.routing_draft_rows(kcat)
            os.makedirs(a.out, exist_ok=True)
            textio.write_csv(os.path.join(a.out, "kpi_input_routing_DRAFT.csv"), header, rows)
            _p(f"draft routing for {len(rows)} KPI(s) written - every row 'Pending classification' until P&TS approves it")
            return 0
        if a.cmd == "selftest":
            res = selftest.run(a.out, contract, libreoffice=not a.no_libreoffice)
            _p(f"self-test: {res['result']} ({sum(t['status'] == 'PASS' for t in res['tests'])}/{len(res['tests'])})")
            for t in res["tests"]:
                if t["status"] != "PASS":
                    _p(f"  {t['id']} {t['test']}: {t['observed'][:300]}")
            return 0 if res["result"] != "FAIL" else 1
    except pipeline.BuildError as e:
        _p(f"refused: {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
