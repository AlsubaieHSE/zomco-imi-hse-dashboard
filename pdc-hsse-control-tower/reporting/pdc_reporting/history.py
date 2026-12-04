"""Historical consultant exports: loading, grain index, derivation-method verification and the week merge.

Existing architecture (V2.4.1, README_DATA): <pDataRoot>/source/Consultants/<consultant folder>/Data_Export.csv,
one file per consultant holding every reporting week; Power Query appends every file it finds (no de-duplication).

Merge strategy for a regenerated week ("replace by grain, in place"):
  * every row of every other week is kept verbatim (same file, same position, same field text);
  * the target-week rows of a consultant whose workbook was consolidated are replaced, in place, by the rows
    exported from that workbook - never appended next to their originals;
  * target-week rows of a consultant without a consolidated workbook are kept untouched (nothing is lost);
  * the result must have no duplicate grain key and no duplicate Record_Key across all files (checked).
The original source folder is never written to: the merged files go to a separate output data root.
"""
import collections

from . import excelcalc, sources

LABEL_COLUMNS = ("Consultant_Name", "Project_Name", "Contractor_Name")


def _t(v):
    return "" if v is None else str(v)


def grain_key(r):
    y, w = sources.m_int(r.get("Reporting_Year")), sources.m_int(r.get("Week_No"))
    return (_t(r.get("Consultant_ID")).strip(), _t(r.get("Contract_No")).strip(), _t(r.get("KPI_Code")).strip(), y, w)


def week_key_of(r):
    y, w = sources.m_int(r.get("Reporting_Year")), sources.m_int(r.get("Week_No"))
    if isinstance(y, int) and isinstance(w, int):
        return y * 100 + w
    return None


class History:
    def __init__(self, data_root, contract):
        self.contract = contract
        self.folder, self.files = sources.discover_exports(data_root, contract)
        self.rows = []                       # (file index, row index, row dict)
        for fi, f in enumerate(self.files):
            for ri, r in enumerate(f.rows):
                self.rows.append((fi, ri, r))

    @property
    def available(self):
        return bool(self.rows)

    def all_rows(self):
        return [r for _, _, r in self.rows]

    def weeks(self):
        return sorted({w for w in (week_key_of(r) for _, _, r in self.rows) if w is not None})

    def week_rows(self, week_key):
        return [r for _, _, r in self.rows if week_key_of(r) == week_key]

    def consultants_in_week(self, week_key):
        return sorted({_t(r.get("Consultant_ID")).strip() for r in self.week_rows(week_key)})

    def duplicate_grain(self, rows=None):
        rows = rows if rows is not None else self.all_rows()
        c = collections.Counter(grain_key(r) for r in rows)
        return {k: n for k, n in c.items() if n > 1}

    def duplicate_record_keys(self, rows=None):
        rows = rows if rows is not None else self.all_rows()
        c = collections.Counter(_t(r.get("Record_Key")) for r in rows if _t(r.get("Record_Key")) != "")
        return {k: n for k, n in c.items() if n > 1}

    def schema_report(self):
        cols = [c["name"] for c in self.contract["data_export"]["columns"]]
        out = []
        for f in self.files:
            missing = [c for c in cols if c not in f.header]
            extra = [c for c in f.header if c not in cols and c not in [a["name"] for a in self.contract["data_export"]["additive_columns"]]]
            out.append({"file": f.rel, "rows": len(f.rows), "missing_columns": missing, "extra_columns": extra,
                        "bom": f.info.get("bom"), "width_errors": f.info.get("width_errors", 0), "sha256": f.info.get("sha256")})
        return out


# ----------------------------------------------------------------------------- derivation method verification
def verify_method(rows, kpi_cat):
    """Find how the source derived Achievement_Pct, Status_Key, RAG_Status and Record_Key, using the history itself.
    Nothing is assumed: every candidate is scored against every history row that has the inputs."""
    ev = {"rows_examined": 0, "rows_with_inputs": 0, "direction_master": {"exact": 0, "within_0.01": 0},
          "direction_approved": {"exact": 0, "within_0.01": 0}, "status_ratio": 0, "status_pct": 0, "status_rows": 0,
          "rag_from_status": 0, "rag_rows": 0, "rag_labels": {}, "blank_achievement_rag_labels": {}, "record_key_templates": {}}
    templates = collections.Counter()
    for r in rows:
        ev["rows_examined"] += 1
        t = excelcalc.key_from_template  # noqa: F841 (documentation: inverse of template_from_key)
        tpl = excelcalc.template_from_key(_t(r.get("Record_Key")), _t(r.get("Consultant_ID")), _t(r.get("Contract_No")),
                                          _t(r.get("KPI_Code")), _t(r.get("Reporting_Year")), sources.m_int(r.get("Week_No")))
        templates[tpl] += 1
        rag = _t(r.get("RAG_Status"))
        ev["rag_labels"][rag] = ev["rag_labels"].get(rag, 0) + 1
        v, tg, a = sources.m_number(r.get("KPI_Value")), sources.m_number(r.get("Target")), sources.m_number(r.get("Achievement_Pct"))
        sk = sources.m_int(r.get("Status_Key"))
        if a is None:
            ev["blank_achievement_rag_labels"][rag] = ev["blank_achievement_rag_labels"].get(rag, 0) + 1
        k = kpi_cat.get(_t(r.get("KPI_Code"))) if kpi_cat else None
        if not (excelcalc.is_num(v) and excelcalc.is_num(tg)) or k is None:
            continue
        ev["rows_with_inputs"] += 1
        for label, direction in (("direction_master", k["Performance_Direction"]), ("direction_approved", k["Performance_Direction_Approved"])):
            ratio = excelcalc.achievement_ratio(v, tg, direction)
            pct = excelcalc.achievement_pct(ratio)
            if excelcalc.is_num(a) and pct is not None:
                if float(a) == float(pct):
                    ev[label]["exact"] += 1
                if abs(float(a) - float(pct)) <= 0.01 + 1e-9:
                    ev[label]["within_0.01"] += 1
        ratio = excelcalc.achievement_ratio(v, tg, k["Performance_Direction"])
        pct = excelcalc.achievement_pct(ratio)
        if isinstance(sk, int):
            ev["status_rows"] += 1
            ev["status_ratio"] += int(excelcalc.status_key(ratio, pct, "ratio") == sk)
            ev["status_pct"] += int(excelcalc.status_key(ratio, pct, "pct") == sk)
            if rag:
                ev["rag_rows"] += 1
                ev["rag_from_status"] += int(excelcalc.rag_label(sk) == rag)
    ev["record_key_templates"] = {str(k): n for k, n in templates.most_common(10)}
    basis = "pct" if ev["status_pct"] > ev["status_ratio"] else "ratio"
    blanks = {k: n for k, n in ev["blank_achievement_rag_labels"].items()}
    blank_rag = next(iter(blanks)) if len(blanks) == 1 else ""
    top_tpl, top_n = (templates.most_common(1)[0] if templates else (None, 0))
    tpl_verified = top_tpl is not None and top_n == ev["rows_examined"] and ev["rows_examined"] > 0
    n = ev["rows_with_inputs"]
    verified = (n > 0 and ev["direction_master"]["exact"] == n and ev["status_rows"] > 0 and
                max(ev["status_ratio"], ev["status_pct"]) == ev["status_rows"] and ev["rag_from_status"] == ev["rag_rows"])
    m = excelcalc.Method(status_basis=basis, blank_rag=blank_rag,
                         record_key_template=top_tpl if tpl_verified else None, verified=verified, evidence=ev)
    return m


# ----------------------------------------------------------------------------- merge
def merge_week(history, target_week, new_rows_by_consultant, out_columns, relabel=None, add_columns=()):
    """Return ({relative path: (header, rows as lists)}, log).

    new_rows_by_consultant: {Consultant_ID: [row dict (CSV text values)]} for the target week.
    relabel(row dict) -> dict of label column -> governed value (governed export-name mode) or None.
    add_columns: additive columns (e.g. Contractor_ID) present in new rows and filled for history rows by relabel()."""
    out = {}
    log = {"files": [], "kept_rows": 0, "replaced_rows": 0, "inserted_rows": 0, "relabelled_cells": 0, "new_files": []}
    placed = set()
    owner_file = {}
    for fi, f in enumerate(history.files):                     # where does each consultant's target week live?
        for r in f.rows:
            if week_key_of(r) == target_week:
                owner_file.setdefault(_t(r.get("Consultant_ID")).strip(), fi)
    rows_per_file = collections.Counter()
    for fi, f in enumerate(history.files):
        for r in f.rows:
            rows_per_file[(fi, _t(r.get("Consultant_ID")).strip())] += 1
    for cid in new_rows_by_consultant:
        if cid not in owner_file:
            cands = [(n, -fi) for (fi, c), n in rows_per_file.items() if c == cid]
            if cands:
                owner_file[cid] = -max(cands)[1]

    def emit(row_dict, header):
        return [_t(row_dict.get(c)) for c in header]

    for fi, f in enumerate(history.files):
        header = list(f.header)
        for c in list(out_columns) + list(add_columns):
            if c not in header and (c in add_columns or c in out_columns):
                header.append(c)
        rows_out = []
        entry = {"file": f.rel, "rows_in": len(f.rows), "kept": 0, "replaced": 0, "inserted": 0, "relabelled_cells": 0}
        for r in f.rows:
            cid = _t(r.get("Consultant_ID")).strip()
            if week_key_of(r) == target_week and cid in new_rows_by_consultant:
                entry["replaced"] += 1
                if cid not in placed and owner_file.get(cid) == fi:
                    for nr in new_rows_by_consultant[cid]:
                        rows_out.append(emit(nr, header))
                    entry["inserted"] += len(new_rows_by_consultant[cid])
                    placed.add(cid)
                continue
            rr = dict(r)
            if relabel is not None:
                changes = relabel(rr) or {}
                for c, v in changes.items():
                    if c in LABEL_COLUMNS and _t(rr.get(c)) != _t(v):
                        entry["relabelled_cells"] += 1
                    rr[c] = v
            rows_out.append(emit(rr, header))
            entry["kept"] += 1
        for cid, nrs in sorted(new_rows_by_consultant.items()):
            if cid not in placed and owner_file.get(cid) == fi:
                rows_out.extend(emit(nr, header) for nr in nrs)
                entry["inserted"] += len(nrs)
                placed.add(cid)
        out[f.rel] = (header, rows_out)
        log["files"].append(entry)
        log["kept_rows"] += entry["kept"]
        log["replaced_rows"] += entry["replaced"]
        log["inserted_rows"] += entry["inserted"]
        log["relabelled_cells"] += entry["relabelled_cells"]
    folder_rel = history.contract["data_export"]["folder"].replace("\\", "/")
    for cid, nrs in sorted(new_rows_by_consultant.items()):
        if cid in placed:
            continue
        rel = f"{folder_rel}/{cid}/{history.contract['data_export']['file_name']}"
        header = list(out_columns) + [c for c in add_columns if c not in out_columns]
        out[rel] = (header, [emit(nr, header) for nr in nrs])
        log["new_files"].append(rel)
        log["inserted_rows"] += len(nrs)
        placed.add(cid)
    return out, log
