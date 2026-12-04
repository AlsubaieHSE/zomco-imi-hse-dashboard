"""Deterministic text / CSV / hashing helpers (no third-party dependencies)."""
import csv
import hashlib
import io
import json
import os

BOM = b"\xef\xbb\xbf"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv_raw(path):
    """Read a CSV exactly as Power Query's Csv.Document(65001, QuoteStyle.Csv) sees it.

    Returns (header, rows, info). Every value stays TEXT (empty field = ""), nothing is typed or trimmed.
    """
    with open(path, "rb") as f:
        data = f.read()
    info = {"bom": data.startswith(BOM), "bytes": len(data), "sha256": sha256_bytes(data),
            "crlf": b"\r\n" in data}
    text = data.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    while rows and not any(v != "" for v in rows[-1]):       # trailing empty line(s)
        rows.pop()
    if not rows:
        return [], [], info
    header = rows[0]
    body = []
    for r in rows[1:]:
        if len(r) < len(header):
            r = r + [""] * (len(header) - len(r))
        body.append(r)
    info["width_errors"] = sum(1 for r in rows[1:] if len(r) > len(header))
    return header, body, info


def read_csv_dicts(path):
    header, rows, info = read_csv_raw(path)
    return header, [dict(zip(header, r)) for r in rows], info


def write_csv(path, header, rows, bom=True):
    """Write a CSV deterministically: UTF-8 (optional BOM), CRLF, minimal quoting, values written as given."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(header)
    for r in rows:
        w.writerow(["" if v is None else v for v in r])
    data = buf.getvalue().encode("utf-8")
    with open(path, "wb") as f:
        f.write((BOM if bom else b"") + data)
    return sha256_bytes((BOM if bom else b"") + data)


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=False, default=str)
        f.write("\n")


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def relpath(path, root):
    """Portable relative path with forward slashes (never an absolute, machine-specific path)."""
    return os.path.relpath(os.path.abspath(path), os.path.abspath(root)).replace(os.sep, "/")


def md_table(header, rows):
    def cell(v):
        return str("" if v is None else v).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out)
