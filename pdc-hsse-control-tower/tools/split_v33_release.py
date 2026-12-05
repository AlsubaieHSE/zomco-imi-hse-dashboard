"""Split the finished V3.3 release ZIP into independent ZIPs (<= 4 MB each) for download. Packaging only.

Every member is copied from the original ZIP byte-for-byte (same path, same bytes; re-compressed with deflate level 9). Each
output ZIP is a normal, independent archive (no multipart) whose entries keep the original top folder, so all of them extract
into one common folder with the Windows built-in "Extract All". Reassembly is verified against the original ZIP.

Usage: split_v33_release.py <original.zip> <out_dir>
"""
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

LIMIT = 4_000_000          # bytes per archive (4 MB, decimal - conservative vs 4 MiB)
TARGET = 3_850_000         # packing target, leaves room for headers / central directory
ZIP_TIME = (2026, 12, 3, 0, 0, 0)


def group_of(rel):
    p = rel.split("/")
    if p[0] == "01_PowerBI_Project":
        return ("V3.3_01_PowerBI_Project", None)
    if p[0] == "02_Data_V3.2":
        if len(p) > 3 and p[2] == "Consultants" and p[3] == "History_W01-W38":
            return ("V3.3_{n:02d}_Historical_Data_Part{k:02d}", "hist")
        return ("V3.3_02_Data_Master_and_W39", None)
    if p[0] == "02_Data_V3.2_Workbooks":
        return ("V3.3_{n:02d}_Consultant_Workbooks_Part{k:02d}", "wb")
    return ("V3.3_07_Documentation_and_QA", None)


def build_zip(path, members, src):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for info in members:
            zi = zipfile.ZipInfo(info.filename, ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, src.read(info.filename), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return os.path.getsize(path)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    orig, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    src = zipfile.ZipFile(orig)
    infos = [i for i in src.infolist() if not i.is_dir()]
    top = {i.filename.split("/")[0] for i in infos}
    assert len(top) == 1, top
    top = top.pop()
    fixed, seq = {}, {"hist": [], "wb": []}
    for i in infos:
        rel = i.filename[len(top) + 1:]
        g, kind = group_of(rel)
        (seq[kind].append(i) if kind else fixed.setdefault(g, []).append(i))
    # greedy, path-ordered packing of the split groups by compressed size
    parts = {}
    for kind in ("hist", "wb"):
        items = sorted(seq[kind], key=lambda x: x.filename)
        total = sum(i.compress_size + 200 for i in items)
        goal = total / -(-total // TARGET)           # balanced parts, never above TARGET
        cur, size, chunks = [], 0, []
        for i in items:
            c = i.compress_size + 200
            if cur and (size + c > TARGET or size + c / 2 > goal):
                chunks.append(cur)
                cur, size = [], 0
            cur.append(i)
            size += c
        chunks.append(cur)
        parts[kind] = chunks
    # names: required names first, extra parts continue the numbering of their family
    plan = [("V3.3_01_PowerBI_Project", fixed["V3.3_01_PowerBI_Project"]),
            ("V3.3_02_Data_Master_and_W39", fixed["V3.3_02_Data_Master_and_W39"])]
    for kind, label, first in (("hist", "Historical_Data", 3), ("wb", "Consultant_Workbooks", 5)):
        for k, ch in enumerate(parts[kind], 1):
            # required names Part01 (nn) and Part02 (nn+1); any further part continues as Part03... under nn+1
            plan.append((f"V3.3_{first if k == 1 else first + 1:02d}_{label}_Part{k:02d}", ch))
    plan.append(("V3.3_07_Documentation_and_QA", fixed["V3.3_07_Documentation_and_QA"]))
    results = []
    for name, members in plan:
        p = os.path.join(out, name + ".zip")
        s = build_zip(p, members, src)
        results.append({"archive": name + ".zip", "files": len(members), "bytes": s,
                        "uncompressed_bytes": sum(m.file_size for m in members), "sha256": sha(open(p, "rb").read()),
                        "within_4MB": s <= LIMIT})
    # ---- reassembly verification in a clean directory
    work = tempfile.mkdtemp(prefix="v33reasm_")
    seen, dup = set(), []
    for r in results:
        with zipfile.ZipFile(os.path.join(out, r["archive"])) as z:
            assert z.testzip() is None, r["archive"]
            for nm in z.namelist():
                if nm in seen:
                    dup.append(nm)
                seen.add(nm)
            z.extractall(work)
    missing, diff = [], []
    for i in infos:
        f = os.path.join(work, i.filename)
        if not os.path.isfile(f):
            missing.append(i.filename)
        elif sha(open(f, "rb").read()) != sha(src.read(i.filename)):
            diff.append(i.filename)
    extra = []
    for dp, _, fns in os.walk(work):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), work).replace(os.sep, "/")
            if rel not in {i.filename for i in infos}:
                extra.append(rel)
    root = os.path.join(work, top)
    pbip_ok = os.path.isfile(os.path.join(root, "01_PowerBI_Project", "PDC KPI Dashboard.pbip")) and all(
        os.path.isdir(os.path.join(root, "01_PowerBI_Project", d)) for d in ("PDC_KPI_Dashboard.Report", "PDC_KPI_Dashboard.SemanticModel"))
    data_ok = all(os.path.isdir(os.path.join(root, "02_Data_V3.2", d)) for d in
                  ("master", "documentation", "source/Consultants", "source/Consultants/History_W01-W38"))
    v = {"original_zip": os.path.basename(orig), "original_sha256": sha(open(orig, "rb").read()), "original_files": len(infos),
         "archives": results, "reassembled_files": len(seen), "missing": missing, "sha256_differences": diff,
         "duplicate_paths": dup, "unexpected_files": extra, "pbip_structure_preserved": pbip_ok,
         "data_root_structure_preserved": data_ok, "all_archives_within_4MB": all(r["within_4MB"] for r in results)}
    v["status"] = "PASS" if (not missing and not diff and not dup and not extra and pbip_ok and data_ok
                             and len(seen) == len(infos) and v["all_archives_within_4MB"]) else "FAIL"
    shutil.rmtree(work, ignore_errors=True)
    json.dump(v, open(os.path.join(out, "SPLIT_VERIFICATION.json"), "w"), indent=1)
    for r in results:
        print(f"{r['archive']:<48} {r['files']:>4} files {r['bytes'] / 1e6:6.2f} MB")
    print({k: v[k] for k in ("original_files", "reassembled_files", "status")}, "missing", len(missing), "diff", len(diff), "dup", len(dup))
    sys.exit(0 if v["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
