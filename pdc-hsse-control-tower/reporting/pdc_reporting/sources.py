"""Readers for every source the Power BI model reads, emulating the Power Query semantics.

Data root layout (= pDataRoot of the PBIP):
    <root>/source/Consultants/**/Data_Export.csv           consultant exports (all weeks)
    <root>/source/Consultants/**/Submission_Register.csv   optional register
    <root>/source/PDC_KPI_Dashboard_DEMO.xlsx              '01 KPI Master', '03 Submission Calendar'
    <root>/documentation/KPI_Direction_Change_Log.xlsx     'Change Log'
    <root>/master/*.csv                                    governed entity master (V2.4.1)
"""
import datetime as dt
import os
import re

from . import textio

EXCEL_EPOCH = dt.datetime(1899, 12, 30)


# ----------------------------------------------------------------------------- paths
def find_ci(parent, name):
    """Case-insensitive child lookup (Windows paths are case-insensitive; uploads may differ in case)."""
    if not parent or not os.path.isdir(parent):
        return None
    exact = os.path.join(parent, name)
    if os.path.exists(exact):
        return exact
    low = name.lower()
    for child in sorted(os.listdir(parent)):
        if child.lower() == low:
            return os.path.join(parent, child)
    return None


def resolve(root, windows_rel):
    """Resolve a contract path such as 'source\\Consultants' below root, case-insensitively."""
    cur = root
    for part in windows_rel.replace("/", "\\").split("\\"):
        if not part:
            continue
        cur = find_ci(cur, part)
        if cur is None:
            return None
    return cur


# ----------------------------------------------------------------------------- value semantics
def m_text(v):
    """Power Query 'type text' after Csv.Document: the raw string ('' stays '')."""
    return v


def m_number(v):
    """Power Query number conversion of a CSV field: '' -> null; unparsable -> ('ERROR', text)."""
    if v is None:
        return None
    s = str(v).strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return ("ERROR", s)


def m_int(v):
    n = m_number(v)
    if n is None or isinstance(n, tuple):
        return n
    if n != int(n):
        return ("ERROR", str(v))      # Int64.Type conversion of a fraction is not exact - report it
    return int(n)


DATE_PATTERNS = [
    ("iso", re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")),
    ("iso_time", re.compile(r"^(\d{4})-(\d{2})-(\d{2})[ T]\d{2}:\d{2}(:\d{2})?$")),
    ("dmy_slash", re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")),
]


def parse_date_text(s):
    """Parse a date written in a CSV. Returns (date, pattern) or (None, None) for blank, ('ERROR', s) otherwise.
    Only unambiguous ISO forms are accepted automatically; d/m/y vs m/d/y is reported as ambiguous."""
    if s is None or str(s).strip() == "":
        return None, None
    s = str(s).strip()
    for name, rx in DATE_PATTERNS:
        m = rx.match(s)
        if not m:
            continue
        try:
            if name.startswith("iso"):
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), name
            return ("AMBIGUOUS", s), name
        except ValueError:
            return ("ERROR", s), name
    return ("ERROR", s), None


def excel_serial_to_datetime(v):
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return EXCEL_EPOCH + dt.timedelta(days=f)


# ----------------------------------------------------------------------------- consultant exports
class ExportFile:
    def __init__(self, path, root, header, rows, info):
        self.path = path
        self.rel = textio.relpath(path, root)
        self.header = header
        self.rows = rows            # list[dict] - raw text values
        self.info = info
        self.folder = os.path.basename(os.path.dirname(path))


def discover_exports(data_root, contract):
    """Every file Power Query would read: exact (case-sensitive) name, not hidden, any depth."""
    spec = contract["data_export"]
    folder = resolve(data_root, spec["folder"])
    found = []
    if folder is None:
        return None, found
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames.sort()
        for fn in sorted(filenames):
            if fn == spec["file_name"] and not fn.startswith("."):
                p = os.path.join(dirpath, fn)
                header, rows, info = textio.read_csv_dicts(p)
                found.append(ExportFile(p, data_root, header, rows, info))
    return folder, found


def discover_registers(data_root, contract):
    spec = contract["submission_register"]
    folder = resolve(data_root, spec["folder"])
    out = []
    if folder is None:
        return out
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames.sort()
        for fn in sorted(filenames):
            if fn == spec["file_name"] and not fn.startswith("."):
                p = os.path.join(dirpath, fn)
                header, rows, info = textio.read_csv_dicts(p)
                out.append({"path": p, "rel": textio.relpath(p, data_root), "header": header, "rows": rows, "info": info})
    return out


# ----------------------------------------------------------------------------- Excel sheets (KPI master, calendar, governance)
def read_sheet_table(path, sheet, skip, required_cols):
    """Emulate Excel.Workbook(...){[Item=sheet]}[Data] -> Table.Skip(skip) -> PromoteHeaders -> remove blank rows.

    Returns (rows as list[dict], report dict)."""
    rep = {"file": path, "sheet": sheet, "status": "OK", "detail": "", "rows": 0, "missing_columns": [],
           "header_row_used_range": skip + 1}
    if path is None or not os.path.isfile(path):
        rep.update(status="MISSING", detail="file not found")
        return [], rep
    try:
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
    except Exception as e:  # unreadable workbook
        rep.update(status="MISSING", detail=f"not a readable .xlsx ({type(e).__name__})")
        return [], rep
    if sheet not in wb.sheetnames:
        rep.update(status="SCHEMA_ERROR", detail=f"sheet '{sheet}' not found (sheets: {', '.join(wb.sheetnames)})")
        return [], rep
    ws = wb[sheet]
    grid = [list(r) for r in ws.iter_rows(min_row=ws.min_row, min_col=ws.min_column,
                                          max_row=ws.max_row, max_col=ws.max_column, values_only=True)]
    rep["used_range_top_left"] = f"{openpyxl.utils.get_column_letter(ws.min_column)}{ws.min_row}"
    if len(grid) <= skip:
        rep.update(status="SCHEMA_ERROR", detail="sheet has fewer rows than the header position")
        return [], rep
    header = ["" if v is None else str(v).strip() if isinstance(v, str) else str(v) for v in grid[skip]]
    missing = [c for c in required_cols if c not in header]
    if missing:
        # diagnostic only: where is the header really?
        for i, r in enumerate(grid[:30]):
            vals = [str(v) for v in r if v is not None]
            if required_cols and required_cols[0] in vals:
                rep["header_found_at_used_range_row"] = i + 1
                break
        rep.update(status="SCHEMA_ERROR", missing_columns=missing,
                   detail="missing columns: " + ", ".join(missing))
        return [], rep
    rows = []
    for r in grid[skip + 1:]:
        if all(v is None or (isinstance(v, str) and v == "") for v in r):
            continue
        rows.append({h: v for h, v in zip(header, r) if h})
    rep["rows"] = len(rows)
    rep["detail"] = f"{len(rows)} data row(s); required columns present"
    return rows, rep


def _s(v):
    """Cell value -> clean text or None (Excel strings are trimmed for keys only)."""
    if v is None:
        return None
    if isinstance(v, float) and v == int(v):
        v = int(v)
    s = str(v)
    return s if s.strip() != "" else None


def read_kpi_master(data_root, contract):
    spec = contract["kpi_master"]
    path = resolve(data_root, spec["file"])
    cols = [c["name"] for c in spec["columns"]]
    rows, rep = read_sheet_table(path, spec["sheet"], spec["skip_rows"], [c for c in cols if c not in spec["ignored_columns"]])
    rep["file"] = spec["file"]
    out = []
    for r in rows:
        code = _s(r.get("KPI_Code"))
        if code is None:
            continue
        rec = {c: r.get(c) for c in cols if c not in spec["ignored_columns"]}
        rec["KPI_Code"] = code.strip()
        sid = rec.get("Source_ID")
        rec["Source_ID"] = int(sid) if isinstance(sid, (int, float)) and sid == int(sid) else _s(sid)
        tgt = rec.get("Target")
        rec["Target"] = float(tgt) if isinstance(tgt, (int, float)) else (m_number(tgt) if tgt not in (None, "") else None)
        # pass-through of any additional master columns (e.g. an explicit input-route column)
        for k, v in r.items():
            if k not in rec:
                rec[k] = v
        out.append(rec)
    return out, rep


def read_calendar(data_root, contract):
    spec = contract["calendar"]
    path = resolve(data_root, spec["file"])
    cols = [c["name"] for c in spec["columns"] if c["name"] not in spec["ignored_columns"]]
    rows, rep = read_sheet_table(path, spec["sheet"], spec["skip_rows"], cols)
    rep["file"] = spec["file"]
    weeks = []
    for r in rows:
        try:
            wk = int(float(r.get("Week_No")))
            yr = int(float(r.get("Reporting_Year")))
        except (TypeError, ValueError):
            continue
        weeks.append({
            "Reporting_Year": yr, "Week_No": wk, "Week_Key": yr * 100 + wk,
            "Week_Label": _s(r.get("Week_Label")),
            "Week_Start": excel_serial_to_datetime(r.get("Week_Start")),
            "Week_End": excel_serial_to_datetime(r.get("Week_End")),
            "Input_Open_DateTime": excel_serial_to_datetime(r.get("Input_Open_DateTime")),
            "Submission_Deadline": excel_serial_to_datetime(r.get("Submission_Deadline")),
            "Calculated_Status": _s(r.get("Calculated_Status")),
        })
    weeks.sort(key=lambda w: w["Week_Key"])
    return weeks, rep


def read_governance(data_root, contract):
    spec = contract["governance"]
    path = resolve(data_root, spec["file"])
    cols = [c["name"] for c in spec["columns"]]
    rows, rep = read_sheet_table(path, spec["sheet"], spec["skip_rows"], cols)
    rep["file"] = spec["file"]
    out = {}
    dupes = []
    for r in rows:
        code = _s(r.get("KPI_Code"))
        if code is None:
            continue
        code = code.strip()
        if code in out:
            dupes.append(code)
            continue          # Table.NestedJoin would DUPLICATE the KPI row - reported as an error below
        out[code] = {
            "Is_Rated": "Y" if r.get("Rated_in_RAG") == "Yes" else "N",          # exact M rule
            "Performance_Direction_Approved": _s(r.get("New_Direction")),
            "Old_Direction": _s(r.get("Old_Direction")),
            "Current_Target": r.get("Current_Target"),
            "Action": _s(r.get("Action")), "Reason": _s(r.get("Reason")),
        }
    if dupes:
        rep["status"] = "SCHEMA_ERROR"
        rep["detail"] = f"duplicate KPI_Code in the change log ({', '.join(sorted(set(dupes))[:5])}) - the model join would duplicate KPI rows"
    return out, rep


# ----------------------------------------------------------------------------- entity master (V2.4.1 readers)
def read_master_csv(path, cols):
    """Emulate the V2.4.1 Entity_*_Raw readers: select columns by name, trim, '' -> null."""
    if path is None or not os.path.isfile(path):
        return None
    header, rows, _ = textio.read_csv_dicts(path)
    out = []
    for r in rows:
        rec = {}
        for c in cols:
            v = r.get(c)
            t = "" if v is None else str(v).strip()
            rec[c] = t if t != "" else None
        out.append(rec)
    return out
