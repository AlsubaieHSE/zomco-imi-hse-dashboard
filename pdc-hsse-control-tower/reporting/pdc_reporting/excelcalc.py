"""Python mirror of every formula the generator writes into a workbook.

The generator stores the mirror's result as the formula's cached value, so a workbook opened in Excel shows the
correct values immediately and the consolidator can read them without Excel. Python does NOT evaluate Excel
formulas: the mirror re-implements the same arithmetic, and two independent checks prove the two agree:
  * tests/recalc_check.py recalculates the generated workbooks with LibreOffice and compares every formula cell;
  * the consolidator re-computes each row from the input cells and rejects a workbook whose stored values differ.
"""
import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

RAG_LABELS = {1: "On Target", 2: "At Risk", 3: "Critical"}
BLANK = ""


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def excel_round(x, digits):
    """Excel ROUND: the stored double is first reduced to 15 significant digits, then rounded half away from zero."""
    if x is None:
        return None
    d = Decimal(format(x, ".15g"))
    q = Decimal(1).scaleb(-digits)
    r = d.quantize(q, rounding=ROUND_HALF_UP) if d >= 0 else -((-d).quantize(q, rounding=ROUND_HALF_UP))
    f = float(r)
    return int(f) if f == int(f) and abs(f) < 1e15 else f


def is_blank(v):
    return v is None or v == ""


def xeq(a, b):
    """Excel '=' between two cell values: blank equals blank / empty text; numbers compare numerically;
    text compares case-insensitively; number vs text and booleans vs anything else are unequal."""
    if is_blank(a) or is_blank(b):
        return is_blank(a) and is_blank(b)
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if is_num(a) and is_num(b):
        return float(a) == float(b)
    if isinstance(a, str) and isinstance(b, str):
        return a.casefold() == b.casefold()
    return False


def same(a, b):
    """Workbook 'unchanged' test (Value_Changed): both blank, or Excel-equal."""
    if is_blank(a) or is_blank(b):
        return is_blank(a) and is_blank(b)
    return xeq(a, b)


# ----------------------------------------------------------------------------- performance arithmetic
def achievement_ratio(value, target, direction):
    """Identical to FactKPI Achievement_Pct_Baseline (V2.4.1 M code)."""
    if not is_num(value) or not is_num(target):
        return None
    if target == 0:
        return 1 if value == 0 else 0
    if "lower is better" in (direction or "").lower():
        if value <= target:
            return 1
        return None if value == 0 else target / value
    return value / target


def achievement_pct(ratio):
    return None if ratio is None else excel_round(ratio * 100, 2)


def status_key(ratio, pct, basis="ratio"):
    if basis == "pct":
        if pct is None:
            return None
        return 1 if pct >= 100 else 2 if pct >= 90 else 3
    if ratio is None:
        return None
    return 1 if ratio >= 1 else 2 if ratio >= 0.9 else 3


def rag_label(key, blank_label=""):
    return RAG_LABELS.get(key, blank_label) if key is not None else blank_label


class Method:
    """How the source export derived Achievement_Pct / Status_Key / RAG_Status (verified against history)."""

    def __init__(self, status_basis="ratio", blank_rag="", record_key_template=None, verified=False, evidence=None):
        self.status_basis = status_basis
        self.blank_rag = blank_rag
        self.record_key_template = record_key_template
        self.verified = verified
        self.evidence = evidence or {}

    def as_dict(self):
        return {"status_basis": self.status_basis, "blank_rag_label": self.blank_rag,
                "record_key_template": self.record_key_template, "verified_against_history": self.verified,
                "evidence": self.evidence}


def derived(value, target, direction, loaded, method):
    """Carry-if-unchanged, else compute. loaded = dict of the source record's values (or None for a new record).

    Returns dict(Achievement_Pct, Status_Key, RAG_Status, Changed, Ratio)."""
    ratio = achievement_ratio(value, target, direction)
    changed = True
    if loaded is not None:
        changed = not (same(value, loaded.get("KPI_Value")) and same(target, loaded.get("Target")))
    if loaded is not None and not changed:
        pct = loaded.get("Achievement_Pct")
        sk = loaded.get("Status_Key")
        rag = loaded.get("RAG_Status")
        return {"Achievement_Pct": BLANK if pct in (None, "") else pct, "Status_Key": BLANK if sk in (None, "") else sk,
                "RAG_Status": BLANK if rag in (None, "") else rag, "Changed": False, "Ratio": ratio}
    pct = achievement_pct(ratio)
    sk = status_key(ratio, pct, method.status_basis)
    return {"Achievement_Pct": BLANK if pct is None else pct, "Status_Key": BLANK if sk is None else sk,
            "RAG_Status": rag_label(sk, method.blank_rag) if sk is not None else method.blank_rag,
            "Changed": changed, "Ratio": ratio}


# ----------------------------------------------------------------------------- input / evidence states
INPUT_ENTERED = "Entered"
INPUT_INVALID = "Invalid value"
INPUT_MISSING_REQUIRED = "Missing - required"
INPUT_STATES_BLANK = {
    "CONSULTANT": INPUT_MISSING_REQUIRED,
    "PENDING": "Not entered (route pending)",
    "CENTRAL": "Central source",
    "EXTERNAL": "External system",
    "CALCULATED": "Calculated",
    "NOT_APPLICABLE": "Not applicable",
}
EVID_REFERENCED = "Referenced"
EVID_UNKNOWN = "Reference not in register"
EVID_MISSING = "Required - missing"
EVID_NOT_REQUIRED = "Not required"
EVID_PENDING = "Requirement pending"


def input_status(value, route):
    if value in (None, ""):
        return INPUT_STATES_BLANK.get(route, INPUT_STATES_BLANK["PENDING"])
    if is_num(value):
        return INPUT_ENTERED
    return INPUT_INVALID


def evidence_status(reference, required_flag, evidence_ids):
    if reference not in (None, ""):
        return EVID_REFERENCED if str(reference) in evidence_ids else EVID_UNKNOWN
    if required_flag == "Y":
        return EVID_MISSING
    if required_flag == "N":
        return EVID_NOT_REQUIRED
    return EVID_PENDING


# ----------------------------------------------------------------------------- export text forms
def iso_date(v):
    """Due_Date -> 'yyyy-mm-dd' text (built from YEAR/MONTH/DAY in the workbook, so it is locale-independent)."""
    if v in (None, ""):
        return BLANK
    if isinstance(v, dt.datetime):
        v = v.date()
    if isinstance(v, dt.date):
        return v.isoformat()
    if is_num(v):
        d = dt.datetime(1899, 12, 30) + dt.timedelta(days=float(v))
        return d.date().isoformat()
    return BLANK


def excel_date_serial(d):
    if d is None:
        return None
    if isinstance(d, dt.datetime):
        delta = d - dt.datetime(1899, 12, 30)
        return delta.days + delta.seconds / 86400
    return (d - dt.date(1899, 12, 30)).days


def num_text(v):
    """Number -> CSV text: shortest round-trip form, never exponent notation, '.' decimal separator."""
    if v in (None, ""):
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        s = repr(v)
        if "e" in s or "E" in s:
            s = format(Decimal(s), "f")
        return s
    return str(v)


# ----------------------------------------------------------------------------- Record_Key templates
TOKENS = ("{C}", "{P}", "{K}", "{Y}", "{W2}", "{W}")


def key_from_template(template, consultant_id, contract_no, kpi_code, year, week):
    out = template
    out = out.replace("{C}", str(consultant_id)).replace("{P}", str(contract_no)).replace("{K}", str(kpi_code))
    out = out.replace("{Y}", str(year)).replace("{W2}", "%02d" % int(week)).replace("{W}", str(int(week)))
    return out


def template_from_key(key, consultant_id, contract_no, kpi_code, year, week):
    """Express a Record_Key as a template of the record's own field values (greedy, longest value first)."""
    if key in (None, "") or "{" in key or "}" in key:
        return None
    forms = [("{C}", str(consultant_id or "")), ("{P}", str(contract_no or "")), ("{K}", str(kpi_code or "")),
             ("{Y}", str(year or ""))]
    try:
        w = int(week)
        forms += [("{W2}", "%02d" % w), ("{W}", str(w))]
    except (TypeError, ValueError):
        pass
    forms = [f for f in forms if f[1]]
    i, out = 0, []
    while i < len(key):
        best = None
        for tok, val in forms:
            if key.startswith(val, i) and (best is None or len(val) > len(best[1])):
                best = (tok, val)
        if best:
            out.append(best[0])
            i += len(best[1])
        else:
            out.append(key[i])
            i += 1
    return "".join(out)


def excel_key_formula(template, refs):
    """Excel concatenation formula for a template. refs maps token -> Excel expression."""
    parts, buf, i = [], "", 0
    while i < len(template):
        hit = None
        for tok in TOKENS:
            if template.startswith(tok, i):
                hit = tok
                break
        if hit:
            if buf:
                parts.append('"' + buf.replace('"', '""') + '"')
                buf = ""
            parts.append(refs[hit])
            i += len(hit)
        else:
            buf += template[i]
            i += 1
    if buf:
        parts.append('"' + buf.replace('"', '""') + '"')
    return "&".join(parts) if parts else '""'
