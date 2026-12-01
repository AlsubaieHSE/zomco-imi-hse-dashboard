"""Static semantic validation of a PBIP: TMDL inventory, relationship integrity,
DAX measure references, and report-to-model field binding."""
import re, os, sys, json, glob
root = sys.argv[1]
sm = glob.glob(os.path.join(root, "*.SemanticModel"))[0]
rp = glob.glob(os.path.join(root, "*.Report"))[0]
tables = {}
def unq(n): 
    n = n.strip()
    return n[1:-1].replace("''","'") if n.startswith("'") else n
for f in glob.glob(os.path.join(sm, "definition/tables/*.tmdl")):
    txt = open(f, encoding="utf-8").read()
    tn = unq(re.match(r"table\s+(.+)", txt).group(1))
    cols, meas, hidden = {}, {}, set()
    lines = txt.split("\n")
    for i, l in enumerate(lines):
        m = re.match(r"\t(column|measure|hierarchy)\s+('(?:[^']|'')+'|[^=\s]+)\s*(=)?\s*(.*)$", l)
        if m:
            kind, name = m.group(1), unq(m.group(2))
            # collect body
            body=[m.group(4)]
            j=i+1
            while j < len(lines) and (lines[j].startswith("\t\t") or lines[j].strip()==""):
                body.append(lines[j]); j+=1
            b="\n".join(body)
            if kind=="column": cols[name]=b
            elif kind=="measure": meas[name]=b
    tables[tn] = {"columns": cols, "measures": meas, "file": os.path.basename(f)}
allmeas = {m: t for t, d in tables.items() for m in d["measures"]}
issues, info = [], {}
# duplicate measure names across model
from collections import Counter
dup = [m for m,c in Counter(m for d in tables.values() for m in d["measures"]).items() if c>1]
if dup: issues.append({"sev":"FAIL","area":"model","msg":f"duplicate measure names {dup}"})
# model.tmdl refs
model = open(os.path.join(sm,"definition/model.tmdl"),encoding="utf-8").read()
reft = [unq(x) for x in re.findall(r"^ref table (.+)$", model, re.M)]
for t in reft:
    if t not in tables: issues.append({"sev":"FAIL","area":"model","msg":f"model ref table {t} has no tmdl"})
for t in tables:
    if t not in reft: issues.append({"sev":"FAIL","area":"model","msg":f"table {t} not referenced in model.tmdl"})
# relationships
rel = open(os.path.join(sm,"definition/relationships.tmdl"),encoding="utf-8").read()
rels=[]
for blk in re.split(r"\n(?=relationship )", rel):
    if not blk.strip(): continue
    name = blk.split("\n")[0].split(" ",1)[1].strip()
    fc = re.search(r"fromColumn:\s*(.+)", blk).group(1).strip(); tc = re.search(r"toColumn:\s*(.+)", blk).group(1).strip()
    def split(c):
        m = re.match(r"('(?:[^']|'')+'|[^.]+)\.(.+)", c); return unq(m.group(1)), unq(m.group(2))
    ft, fcn = split(fc); tt, tcn = split(tc)
    for t,c in ((ft,fcn),(tt,tcn)):
        if t not in tables or c not in tables[t]["columns"]:
            issues.append({"sev":"FAIL","area":"relationship","msg":f"{name}: {t}.{c} missing"})
    rels.append({"name":name,"from":f"{ft}.{fcn}","to":f"{tt}.{tcn}",
                 "crossFilter": (re.search(r"crossFilteringBehavior:\s*(\S+)",blk) or [None,"oneDirection"])[1],
                 "active": "isActive: false" not in blk})
info["relationships"]=rels
# variation relationships / sortByColumn
for t,d in tables.items():
    for c,b in d["columns"].items():
        m = re.search(r"sortByColumn:\s*(.+)", b)
        if m and unq(m.group(1)) not in d["columns"]:
            issues.append({"sev":"FAIL","area":"column","msg":f"{t}.{c} sortByColumn {m.group(1)} missing"})
        m = re.search(r"relationship:\s*(\S+)", b)
        if m and m.group(1) not in [r["name"] for r in rels]:
            issues.append({"sev":"FAIL","area":"column","msg":f"{t}.{c} variation relationship {m.group(1)} missing"})
# DAX refs in measures and calc columns/tables
def strip_strings_comments(s):
    s = re.sub(r"//[^\n]*", "", s); s = re.sub(r"--[^\n]*", "", s)
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S); s = re.sub(r'"(?:[^"]|"")*"', '""', s); return s
for t,d in tables.items():
    for kind, items in (("measure", d["measures"]), ("column", d["columns"])):
        for n,b in items.items():
            expr = b.split("\n\t\tformatString")[0]
            expr = re.split(r"\n\t\t(?:formatString|lineageTag|displayFolder|description|dataType|summarizeBy|isHidden|annotation|changedProperty|sortByColumn|sourceColumn|variation|formatStringDefinition|dataCategory)", expr)[0]
            if kind=="column" and not b.lstrip().startswith(("\n","")) : pass
            e = strip_strings_comments(expr)
            # Table[Col] refs
            for tm, cm in re.findall(r"('(?:[^']|'')+'|\b[A-Za-z_][A-Za-z0-9_]*)\[([^\]]+)\]", e):
                tn = unq(tm)
                if tn in tables:
                    if cm not in tables[tn]["columns"] and cm not in tables[tn]["measures"]:
                        issues.append({"sev":"FAIL","area":"dax","msg":f"{t}[{n}] refs {tn}[{cm}] (missing)"})
                elif tn.upper() not in ("VAR","RETURN"):
                    pass
            # bare [X] refs (not preceded by table name)
            local_cols = set(re.findall(r'"(@?[^"\n]+)"\s*,', expr))   # ADDCOLUMNS/SELECTCOLUMNS names
            for cm in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", e):
                if cm in local_cols: continue
                if cm not in allmeas and not re.fullmatch(r"Value\d*", cm) and not any(cm in tables[x]["columns"] for x in tables):
                    issues.append({"sev":"FAIL","area":"dax","msg":f"{t}[{n}] refs [{cm}] (no such measure/column)"})
# Report field refs
pdir = os.path.join(rp,"definition/pages")
order = json.load(open(os.path.join(pdir,"pages.json")))["pageOrder"]
pages = sorted(os.listdir(pdir)); pages=[p for p in pages if os.path.isdir(os.path.join(pdir,p))]
for p in order:
    if p not in pages: issues.append({"sev":"FAIL","area":"report","msg":f"pageOrder {p} has no folder"})
for p in pages:
    if p not in order: issues.append({"sev":"FAIL","area":"report","msg":f"page folder {p} missing from pageOrder"})
fieldrefs=0
def walk(o, ctx, aliases):
    global fieldrefs
    if isinstance(o, dict):
        if "From" in o and isinstance(o["From"], list):
            aliases = dict(aliases); aliases.update({x["Name"]: x["Entity"] for x in o["From"] if "Name" in x and "Entity" in x})
        for k in ("Measure","Column","Aggregation","HierarchyLevel"):
            if k in o and isinstance(o[k], dict) and "Property" in o[k] and "Expression" in o[k]:
                sr = o[k]["Expression"].get("SourceRef",{})
                ent = sr.get("Entity") or aliases.get(sr.get("Source"))
                prop = o[k]["Property"]; fieldrefs+=1
                if ent not in tables: issues.append({"sev":"FAIL","area":"report","msg":f"{ctx}: entity {ent} missing"})
                elif k=="Measure" and prop not in tables[ent]["measures"]: issues.append({"sev":"FAIL","area":"report","msg":f"{ctx}: measure {ent}.{prop} missing"})
                elif k=="Column" and prop not in tables[ent]["columns"]: issues.append({"sev":"FAIL","area":"report","msg":f"{ctx}: column {ent}.{prop} missing"})
        if "pageNavigation" in o or "navigationSection" in o: pass
        for v in o.values(): walk(v, ctx, aliases)
    elif isinstance(o, list):
        for v in o: walk(v, ctx, aliases)
names=set()
visual_count={}
for p in pages:
    pj=json.load(open(os.path.join(pdir,p,"page.json")))
    if pj.get("name")!=p: issues.append({"sev":"FAIL","area":"report","msg":f"page {p} name mismatch {pj.get('name')}"})
    walk(pj, f"page {p}", {})
    vis = glob.glob(os.path.join(pdir,p,"visuals/*/visual.json")); visual_count[pj.get("displayName")]=len(vis)
    vnames=set()
    for v in vis:
        vj=json.load(open(v)); vn=os.path.basename(os.path.dirname(v))
        if vj.get("name")!=vn: issues.append({"sev":"FAIL","area":"report","msg":f"visual folder {vn} name mismatch"})
        vnames.add(vn)
        walk(vj, f"{pj.get('displayName')}/{vn}", {})
        pos=vj.get("position",{})
        if pos.get("x",0)+pos.get("width",0)>pj["width"]+1 or pos.get("y",0)+pos.get("height",0)>pj["height"]+1:
            issues.append({"sev":"WARN","area":"layout","msg":f"{pj.get('displayName')}/{vn} exceeds page bounds"})
    for v in vis:
        vj=json.load(open(v)); pg=vj.get("parentGroupName")
        if pg and pg not in vnames: issues.append({"sev":"FAIL","area":"report","msg":f"{vn} parent group {pg} missing"})
    # navigation targets
    for v in vis:
        s=open(v).read()
        for tgt in re.findall(r"\"navigationSection\"[^}]*?\"Value\":\s*\"'([^']+)'\"", s):
            if tgt not in pages: issues.append({"sev":"FAIL","area":"report","msg":f"{v}: navigation target {tgt} missing"})
# bookmarks
bm = glob.glob(os.path.join(rp,"definition/bookmarks/*.json"))
info.update({"tables":{t:{"columns":len(d["columns"]),"measures":len(d["measures"])} for t,d in tables.items()},
             "measure_count":len(allmeas),"pages":len(pages),"visuals_per_page":visual_count,"field_refs_checked":fieldrefs,
             "bookmarks":len(bm)})
out={"root":root,"summary":{"fail":sum(i["sev"]=="FAIL" for i in issues),"warn":sum(i["sev"]=="WARN" for i in issues)},"issues":issues,"inventory":info}
json.dump(out,open(sys.argv[2],"w"),indent=2)
print(json.dumps(out["summary"]), "measures", len(allmeas), "fieldrefs", fieldrefs, "bookmarks", len(bm))
for i in issues: print(i["sev"], i["area"], i["msg"])

# ---- Lexical balance check for every expression block (DAX measures/columns, M partitions/expressions) ----
def balance(text):
    t = re.sub(r'"(?:[^"]|"")*"', '""', text)   # strings
    t = re.sub(r"//[^\n]*", "", t)
    st, pairs = [], {")":"(", "]":"[", "}":"{"}
    for ch in t:
        if ch in "([{": st.append(ch)
        elif ch in ")]}":
            if not st or st[-1] != pairs[ch]: return False
            st.pop()
    return not st
bad = []
for f in glob.glob(os.path.join(sm, "definition/**/*.tmdl"), recursive=True):
    txt = open(f, encoding="utf-8").read()
    blocks = re.split(r"\n\t?(?=(?:measure|column|partition|expression|table|relationship)\s)", txt)
    for b in blocks:
        head = b.strip().split("\n")[0][:80]
        body = "\n".join(l for l in b.split("\n") if not re.match(r"\s*(lineageTag|formatString|displayFolder|annotation|///)", l))
        if body.count('"') % 2: bad.append(f"{os.path.basename(f)}: odd quote count in '{head}'")
        elif not balance(body): bad.append(f"{os.path.basename(f)}: unbalanced brackets in '{head}'")
print("lexical balance issues:", len(bad))
for b in bad: print("  FAIL", b)
