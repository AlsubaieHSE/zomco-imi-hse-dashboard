"""Independent recalculation check with LibreOffice (headless).

The generator writes every formula together with the value its Python mirror computed. Python does not evaluate
Excel formulas, so this check lets a real spreadsheet engine do it: LibreOffice opens each workbook with forced
recalculation on load (OOXMLRecalcMode = always), saves a copy, and every formula cell of the copy is compared with
the value the generator stored. A planted-wrong-value control proves the recalculation really happened.
This is a development / release check only - neither LibreOffice nor Python is needed by consultants or by Power BI.
"""
import datetime as dt
import glob
import os
import shutil
import subprocess

import openpyxl

from . import excelcalc as xc

RECALC_ITEMS = """
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop></item>
"""


def soffice_path():
    return shutil.which("soffice") or shutil.which("libreoffice")


def _version(exe):
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
        return out.splitlines()[0] if out else "unknown"
    except Exception:  # pragma: no cover
        return "unknown"


def _profile(workdir, exe):
    prof = os.path.abspath(os.path.join(workdir, "lo_profile"))
    url = "file://" + prof
    xcu = os.path.join(prof, "user", "registrymodifications.xcu")
    if not os.path.isfile(xcu):
        subprocess.run([exe, f"-env:UserInstallation={url}", "--headless", "--norestore", "--terminate_after_init"],
                       capture_output=True, timeout=180)
    if os.path.isfile(xcu):
        text = open(xcu, encoding="utf-8").read()
        if "OOXMLRecalcMode" not in text:
            text = text.replace("</oor:items>", RECALC_ITEMS + "</oor:items>")
            open(xcu, "w", encoding="utf-8").write(text)
    else:
        os.makedirs(os.path.dirname(xcu), exist_ok=True)
        open(xcu, "w", encoding="utf-8").write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" '
            'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            + RECALC_ITEMS + "</oor:items>\n")
    return url


def convert(paths, workdir):
    """Recalculate + save copies with LibreOffice. Returns {source path: recalculated copy path or None}."""
    exe = soffice_path()
    if exe is None:
        return None, "LibreOffice not installed"
    url = _profile(workdir, exe)
    outdir = os.path.abspath(os.path.join(workdir, "recalculated"))
    stage = os.path.abspath(os.path.join(workdir, "staged"))
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(stage, exist_ok=True)
    result = {}
    # every input gets a unique staged name (workbooks of different runs share file names); small batches keep runs short
    staged = []
    for i, p in enumerate(paths):
        sp = os.path.join(stage, f"{i:03d}_{os.path.basename(p)}")
        shutil.copyfile(p, sp)
        staged.append((p, sp))
    for i in range(0, len(staged), 8):
        batch = staged[i:i + 8]
        subprocess.run([exe, f"-env:UserInstallation={url}", "--headless", "--norestore", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                        "--outdir", outdir] + [sp for _, sp in batch], capture_output=True, timeout=900)
        for p, sp in batch:
            q = os.path.join(outdir, os.path.basename(sp))
            result[p] = q if os.path.isfile(q) else None
    return result, _version(exe)


def _norm(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, dt.datetime):
        return xc.excel_date_serial(v)
    if isinstance(v, dt.date):
        return xc.excel_date_serial(dt.datetime(v.year, v.month, v.day))
    if isinstance(v, dt.time):
        return (v.hour * 3600 + v.minute * 60 + v.second) / 86400
    return v


def _equal(a, b):
    a, b = _norm(a), _norm(b)
    if xc.is_num(a) and xc.is_num(b):
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)), abs(float(b)))
    return str(a) == str(b)


def compare(original, recalculated):
    """Every formula cell: value stored by the generator vs value computed by LibreOffice."""
    wf = openpyxl.load_workbook(original, data_only=False)
    wv = openpyxl.load_workbook(original, data_only=True)
    wl = openpyxl.load_workbook(recalculated, data_only=True)
    n, diffs = 0, []
    for ws in wf.worksheets:
        if ws.title not in wl.sheetnames:
            diffs.append((ws.title, "-", "sheet missing in the recalculated copy", ""))
            continue
        sv, sl = wv[ws.title], wl[ws.title]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    n += 1
                    a, b = sv[c.coordinate].value, sl[c.coordinate].value
                    if not _equal(a, b):
                        diffs.append((ws.title, c.coordinate, a, b))
    return n, diffs


def run(paths, workdir):
    """Recalculate and compare every workbook in paths. Returns a report dict."""
    conv, version = convert(paths, workdir)
    if conv is None:
        return {"status": "NOT TESTED", "reason": version, "workbooks": []}
    rep = {"engine": version, "workbooks": [], "formula_cells": 0, "differences": 0}
    for p in paths:
        q = conv.get(p)
        if q is None:
            rep["workbooks"].append({"file": os.path.basename(p), "status": "NOT TESTED", "reason": "LibreOffice produced no copy"})
            continue
        n, diffs = compare(p, q)
        rep["formula_cells"] += n
        rep["differences"] += len(diffs)
        rep["workbooks"].append({"file": os.path.basename(p), "formula_cells": n, "differences": len(diffs),
                                 "samples": [list(map(str, d)) for d in diffs[:10]], "status": "PASS" if not diffs and n else "FAIL"})
    tested = [w for w in rep["workbooks"] if w["status"] != "NOT TESTED"]
    rep["status"] = "PASS" if tested and all(w["status"] == "PASS" for w in tested) and len(tested) == len(paths) else (
        "NOT TESTED" if not tested else "FAIL")
    for f in glob.glob(os.path.join(workdir, "recalculated", "*.xlsx")) + glob.glob(os.path.join(workdir, "staged", "*.xlsx")):
        os.remove(f)
    return rep
