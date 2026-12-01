"""Portability check (v2.3).

1. Absolute-path scan of every PBIP text artifact (TMDL, PBIR/PBIP JSON). The only literal allowed is
   the DEFAULT value of the pDataRoot parameter.
2. pDataRoot must be a real Power Query parameter (IsParameterQuery=true).
3. Dependency graph over every M expression / partition: every query that calls a file-system data source
   (File.Contents, Folder.Files, Folder.Contents) must reach pDataRoot through query references, and must
   contain no path literal of its own.
Usage: portability_check.py <project_root> <out.json>
"""
import re, os, sys, glob, json

root, out = sys.argv[1], sys.argv[2]
sm = glob.glob(os.path.join(root, "*.SemanticModel"))[0]
ABS = re.compile(r'(?<![A-Za-z])[A-Za-z]:\\\\?[^"\s]*|\\\\\\\\[A-Za-z0-9_.-]+\\\\|/Users/[^"\s]+|/home/[^"\s]+')
SRC_FN = re.compile(r"\b(File\.Contents|Folder\.Files|Folder\.Contents)\s*\(")

# ---- 1. absolute path scan
hits = []
pats = ["**/*.tmdl", "**/*.json", "*.pbip", "**/*.pbir", "**/*.pbism", "**/.platform"]
files = sorted({f for p in pats for f in glob.glob(os.path.join(root, p), recursive=True)})
for f in files:
    rel = os.path.relpath(f, root)
    if rel.startswith(("docs", "tools", ".schema-cache")) or "/.pbi/localSettings.json" in rel or "BaseThemes" in rel:
        continue
    for n, line in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
        for m in ABS.finditer(line):
            allowed = line.lstrip().startswith("expression pDataRoot =")
            hits.append({"file": rel, "line": n, "match": m.group(0)[:120], "allowed_default_of_pDataRoot": allowed})

# ---- 2/3. M dependency graph
queries = {}
txt = open(os.path.join(sm, "definition/expressions.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
for blk in re.split(r"\n(?=expression )", txt):
    m = re.match(r"expression ('(?:[^']|'')+'|[^\s=]+)\s*=(.*?)(?=\n\t(?:lineageTag|annotation)|\Z)", blk, re.S)
    if m: queries[m.group(1).strip("'")] = m.group(2)
for f in glob.glob(os.path.join(sm, "definition/tables/*.tmdl")):
    t = open(f, encoding="utf-8").read().replace("\r\n", "\n")
    for pm in re.finditer(r"\tpartition ('(?:[^']|'')+'|\S+) = m\n.*?source =(.*?)(?=\n\tannotation|\n\tpartition|\Z)", t, re.S):
        queries["table:" + pm.group(1).strip("'")] = pm.group(2)
names = sorted((q for q in queries if not q.startswith("table:")), key=len, reverse=True)
def strip(m):
    m = re.sub(r"//[^\n]*", "", m)
    return m
def refs(body):
    b = re.sub(r'"(?:[^"]|"")*"', '""', strip(body))
    return {n for n in names if re.search(r"(?<![\w.#\[])" + re.escape(n) + r"(?![\w\]])", b)}
graph = {q: refs(b) for q, b in queries.items()}
def reaches(q, target, seen=None):
    seen = seen or set()
    if q == target: return True
    for r in graph.get(q, ()):
        if r not in seen:
            seen.add(r)
            if reaches(r, target, seen): return True
    return False
param_meta = bool(re.search(r'expression pDataRoot = "[^"]*" meta \[IsParameterQuery=true', txt))
source_queries = []
for q, b in sorted(queries.items()):
    body = strip(b)
    if SRC_FN.search(body):
        lits = [l for l in re.findall(r'"((?:[^"]|"")*)"', body) if ABS.search(l)]
        source_queries.append({"query": q, "functions": sorted(set(SRC_FN.findall(body))),
                               "direct_refs": sorted(graph[q]), "reaches_pDataRoot": reaches(q, "pDataRoot"),
                               "path_literals": lits})
path_queries = {q: queries[q].strip() for q in names if q not in ("pDataRoot",) and re.match(r"(File|Folder)Path_|DataRoot$", q)}

blocking = [h for h in hits if not h["allowed_default_of_pDataRoot"]]
bad_src = [s for s in source_queries if not s["reaches_pDataRoot"] or s["path_literals"]]
res = {"absolute_path_hits": hits, "blocking_absolute_paths": len(blocking),
       "pDataRoot_is_parameter": param_meta,
       "pDataRoot_default": (re.search(r'expression pDataRoot = "([^"]*)"', txt) or [None, None])[1],
       "path_configuration": path_queries, "source_queries": source_queries,
       "source_queries_not_rooted": [s["query"] for s in bad_src],
       "status": "PASS" if (not blocking and param_meta and not bad_src and source_queries) else "FAIL"}
json.dump(res, open(out, "w"), indent=2)
print(json.dumps({k: res[k] for k in ("status", "blocking_absolute_paths", "pDataRoot_is_parameter", "pDataRoot_default", "source_queries_not_rooted")}))
for s in source_queries: print(f"  {s['query']:<28} {','.join(s['functions']):<32} rooted={s['reaches_pDataRoot']} refs={s['direct_refs']}")
