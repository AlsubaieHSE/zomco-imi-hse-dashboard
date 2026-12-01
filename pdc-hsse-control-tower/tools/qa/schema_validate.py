"""Validate every JSON artifact in a PBIP folder against the Microsoft JSON schema it declares.
Schemas are fetched from developer.microsoft.com and cached locally."""
import json, os, sys, hashlib, urllib.request, glob
from jsonschema import Draft7Validator, Draft202012Validator, validators
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

CACHE = sys.argv[2]
def fetch(url):
    fn = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if not os.path.exists(fn):
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        open(fn, "wb").write(data)
    return json.load(open(fn, encoding="utf-8-sig"))

def retrieve(uri):
    return Resource.from_contents(fetch(uri), default_specification=DRAFT7)

registry = Registry(retrieve=retrieve)
root = sys.argv[1]
results = []
for path in sorted(glob.glob(os.path.join(root, "**/*"), recursive=True) + glob.glob(os.path.join(root, "*.pbip"))):
    if os.path.isdir(path) or not (path.endswith(".json") or path.endswith(".pbip") or path.endswith(".pbir") or path.endswith(".pbism") or path.endswith(".platform")):
        continue
    rel = os.path.relpath(path, root)
    if "/BaseThemes/" in rel: 
        try: json.load(open(path, encoding="utf-8-sig")); results.append({"file": rel, "status": "PASS", "check": "JSON parse (theme, no $schema)"})
        except Exception as e: results.append({"file": rel, "status": "FAIL", "check": "JSON parse", "errors": [str(e)]})
        continue
    try:
        doc = json.load(open(path, encoding="utf-8-sig"))
    except Exception as e:
        results.append({"file": rel, "status": "FAIL", "check": "JSON parse", "errors": [str(e)]}); continue
    sch = doc.get("$schema") if isinstance(doc, dict) else None
    if not sch:
        results.append({"file": rel, "status": "WARN", "check": "no $schema declared"}); continue
    try:
        schema = fetch(sch)
    except Exception as e:
        results.append({"file": rel, "status": "FAIL", "check": "schema fetch", "schema": sch, "errors": [str(e)]}); continue
    cls = validators.validator_for(schema, default=Draft7Validator)
    v = cls(schema, registry=registry)
    errs = sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))
    results.append({"file": rel, "schema": sch, "status": "PASS" if not errs else "FAIL", "check": "JSON schema",
                    "errors": [f"{'/'.join(map(str,e.absolute_path))}: {e.message[:300]}" for e in errs[:10]]})
out = {"root": root, "files": len(results),
       "pass": sum(r["status"]=="PASS" for r in results), "fail": sum(r["status"]=="FAIL" for r in results),
       "warn": sum(r["status"]=="WARN" for r in results), "results": results}
json.dump(out, open(sys.argv[3], "w"), indent=2)
print(f"files={out['files']} pass={out['pass']} fail={out['fail']} warn={out['warn']}")
for r in results:
    if r["status"] != "PASS": print(r["status"], r["file"], r.get("check"), r.get("errors", [])[:5])
