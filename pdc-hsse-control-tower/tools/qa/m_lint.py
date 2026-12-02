"""Power Query M structural linter for this PBIP (no external packages).

Parses every M expression in definition/expressions.tmdl and every M partition in definition/tables/*.tmdl with a
recursive-descent parser covering the M grammar used in this project (let/in, if/then/else, each, functions, try/
otherwise/catch, error, records, lists, field/item access, invocation, type expressions, meta, ?? and all binary
operators). It reports:
  * syntax errors (missing/extra commas between let steps, unbalanced brackets, missing then/else/in, stray tokens)
  * unresolved identifiers: a bare (undotted) name that is not a let step, function parameter, record field in scope,
    `_`, or another query/table of the model - i.e. typos in step or query names.
It is a linter, not the Power Query engine: it cannot type-check or evaluate. Exit code 1 on any finding.
Usage: m_lint.py <project_root> [out.json]
"""
import re, sys, os, glob, json

KEYWORDS = {"and", "as", "each", "else", "error", "false", "if", "in", "is", "let", "meta", "not", "null", "or",
            "otherwise", "section", "shared", "then", "true", "try", "type", "catch"}
PRIMITIVE_TYPES = {"any", "anynonnull", "binary", "date", "datetime", "datetimezone", "duration", "function", "list",
                   "logical", "none", "null", "number", "record", "table", "text", "time", "type", "nullable", "optional"}

class MError(Exception):
    pass

def tokenize(src):
    toks, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in " \t\r\n﻿": i += 1; continue
        if src.startswith("//", i):
            j = src.find("\n", i); i = n if j < 0 else j; continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0: raise MError("unterminated block comment")
            i = j + 2; continue
        if c == '"' or src.startswith('#"', i):
            q = i + (2 if c == "#" else 1); j = q; buf = []
            while True:
                if j >= n: raise MError(f"unterminated text literal at offset {i}")
                if src[j] == '"':
                    if j + 1 < n and src[j + 1] == '"': buf.append('"'); j += 2; continue
                    break
                buf.append(src[j]); j += 1
            toks.append(("QID" if c == "#" else "STR", "".join(buf), i)); i = j + 1; continue
        m = re.match(r"0[xX][0-9A-Fa-f]+|(\d+(\.\d+)?|\.\d+)([eE][+-]?\d+)?", src[i:])
        if m and (c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit())):
            toks.append(("NUM", m.group(0), i)); i += len(m.group(0)); continue
        m = re.match(r"#?[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", src[i:])
        if m:
            w = m.group(0)
            toks.append(("KW" if w in KEYWORDS else "ID", w, i)); i += len(w); continue
        for op in ("...", "??", "=>", "<>", "<=", ">=", "..", "=", "<", ">", "&", "+", "-", "*", "/", "?", "@", "!",
                   "(", ")", "[", "]", "{", "}", ",", ";", "."):
            if src.startswith(op, i):
                toks.append(("OP", op, i)); i += len(op); break
        else:
            raise MError(f"unexpected character {c!r} at offset {i}")
    toks.append(("EOF", "", n))
    return toks

class Parser:
    def __init__(self, src, known):
        self.t = tokenize(src); self.p = 0; self.known = known; self.scopes = [set()]; self.unresolved = []
    # ---- helpers
    def peek(self, k=0): return self.t[min(self.p + k, len(self.t) - 1)]
    def at(self, v, k=0): tok = self.peek(k); return tok[1] == v and tok[0] in ("OP", "KW")
    def next(self): tok = self.t[self.p]; self.p += 1; return tok
    def expect(self, v):
        tok = self.next()
        if tok[1] != v or tok[0] not in ("OP", "KW"):
            raise MError(f"expected '{v}' but found '{tok[1] or 'end of expression'}' at offset {tok[2]}")
        return tok
    def ref(self, name, off):
        if "." in name or name.startswith("#") or name == "_" : return
        if any(name in s for s in self.scopes) or name in self.known: return
        self.unresolved.append((name, off))
    # ---- grammar
    def document(self):
        e = self.expression()
        if self.peek()[0] != "EOF":
            tok = self.peek(); raise MError(f"unexpected '{tok[1]}' after end of expression at offset {tok[2]}")
        return e
    def expression(self):
        tok = self.peek()
        if self.at("let"): return self.let_expr()
        if self.at("if"): return self.if_expr()
        if self.at("each"):
            self.next(); self.scopes.append({"_"}); self.expression(); self.scopes.pop(); return
        if self.at("try"):
            self.next(); self.expression()
            if self.at("otherwise"): self.next(); self.expression()
            elif self.at("catch"):
                self.next(); self.expect("("); names = set()
                if self.peek()[0] == "ID": names.add(self.next()[1])
                self.expect(")"); self.expect("=>"); self.scopes.append(names); self.expression(); self.scopes.pop()
            return
        if self.at("error"): self.next(); self.expression(); return
        if self.at("("):
            save = self.p; params = self.try_function_header()
            if params is not None:
                self.scopes.append(params); self.expression(); self.scopes.pop(); return
            self.p = save
        self.coalesce()
    def try_function_header(self):
        try:
            self.expect("("); params = set()
            if not self.at(")"):
                while True:
                    if self.peek()[0] == "ID" and self.peek()[1] == "optional": self.next()
                    tok = self.next()
                    if tok[0] not in ("ID", "QID"): return None
                    params.add(tok[1])
                    if self.at("as"): self.next(); self.type_spec()
                    if self.at(","): self.next(); continue
                    break
            self.expect(")")
            if self.at("as"): self.next(); self.type_spec()
            if not self.at("=>"): return None
            self.next(); return params
        except MError:
            return None
    def let_expr(self):
        self.expect("let"); names = set(); start = self.p
        # pre-scan step names (let is recursive: every step is visible to every other step)
        depth, k, expect_name = 0, self.p, True
        while k < len(self.t):
            ty, v, _ = self.t[k]
            if ty == "KW" and v == "in" and depth == 0:
                break                                                    # the `in` of THIS let
            if ty in ("OP", "KW") and v in ("(", "[", "{", "let", "if"):
                depth += 1                                               # nested let/if or bracket opens
            elif ty in ("OP", "KW") and v in (")", "]", "}", "in", "else"):
                depth -= 1                                               # closes bracket / nested let (in) / if (else)
            elif depth == 0 and ty in ("ID", "QID") and expect_name and k + 1 < len(self.t) and self.t[k + 1][1] == "=":
                names.add(v); expect_name = False
            elif depth == 0 and ty == "OP" and v == ",":
                expect_name = True
            k += 1
        self.scopes.append(names)
        while True:
            tok = self.next()
            if tok[0] not in ("ID", "QID"):
                raise MError(f"expected a step name in let, found '{tok[1]}' at offset {tok[2]}")
            self.expect("=")
            self.expression()
            if self.at(","):
                self.next()
                if self.at("in"): raise MError(f"trailing comma before 'in' at offset {self.peek()[2]}")
                continue
            if self.at("in"): break
            tok = self.peek()
            raise MError(f"missing comma between let steps (found '{tok[1]}' at offset {tok[2]})")
        self.expect("in"); self.expression(); self.scopes.pop()
    def if_expr(self):
        self.expect("if"); self.expression(); self.expect("then"); self.expression(); self.expect("else"); self.expression()
    # binary precedence ladder (lenient: control-flow expressions allowed as operands)
    def coalesce(self):
        self.logical_or()
        while self.at("??"): self.next(); self.operand_or(self.logical_or)
    def operand_or(self, f):
        if any(self.at(k) for k in ("if", "let", "each", "try", "error")): self.expression()
        else: f()
    def logical_or(self):
        self.logical_and()
        while self.at("or"): self.next(); self.operand_or(self.logical_and)
    def logical_and(self):
        self.is_as()
        while self.at("and"): self.next(); self.operand_or(self.is_as)
    def is_as(self):
        self.equality()
        while self.at("is") or self.at("as"): self.next(); self.type_spec()
    def equality(self):
        self.relational()
        while self.at("=") or self.at("<>"): self.next(); self.operand_or(self.relational)
    def relational(self):
        self.additive()
        while any(self.at(o) for o in ("<", ">", "<=", ">=")): self.next(); self.operand_or(self.additive)
    def additive(self):
        self.multiplicative()
        while any(self.at(o) for o in ("+", "-", "&")): self.next(); self.operand_or(self.multiplicative)
    def multiplicative(self):
        self.metadata()
        while self.at("*") or self.at("/"): self.next(); self.operand_or(self.metadata)
    def metadata(self):
        self.unary()
        if self.at("meta"): self.next(); self.unary()
    def unary(self):
        while self.at("+") or self.at("-") or self.at("not"): self.next()
        if any(self.at(k) for k in ("if", "let", "each", "try", "error")): self.expression(); return
        if self.at("type"): self.next(); self.type_spec(); return
        self.primary()
    def type_spec(self):
        while self.peek()[0] == "ID" and self.peek()[1] in ("nullable", "optional"): self.next()
        tok = self.peek()
        if tok[0] == "ID" and tok[1] == "table":
            self.next()
            if self.at("["): self.record_type()
            return
        if self.at("["): self.record_type(); return
        if self.at("{"): self.next(); self.type_spec(); self.expect("}"); return
        if self.at("("): self.next(); self.type_spec(); self.expect(")"); return
        if tok[0] in ("ID", "KW") and (tok[1] in PRIMITIVE_TYPES or "." in tok[1]): self.next(); return
        raise MError(f"expected a type, found '{tok[1]}' at offset {tok[2]}")
    def record_type(self):
        self.expect("[")
        while not self.at("]"):
            if self.at("..."): self.next(); break
            self.gen_ident()
            if self.at("="): self.next(); self.type_spec()
            if self.at(","): self.next(); continue
            break
        self.expect("]")
    def gen_ident(self):
        tok = self.next()
        if tok[0] == "QID": return tok[1]
        if tok[0] not in ("ID", "KW"): raise MError(f"expected a field name, found '{tok[1]}' at offset {tok[2]}")
        parts = [tok[1]]
        while self.peek()[0] in ("ID", "KW", "NUM") and not self.at("=") and not self.at("]") and not self.at(","):
            parts.append(self.next()[1])
        return " ".join(parts)
    def primary(self):
        tok = self.peek()
        if tok[0] in ("NUM", "STR"): self.next()
        elif tok[0] == "KW" and tok[1] in ("true", "false", "null"): self.next()
        elif tok[0] in ("ID", "QID"):
            self.next(); self.ref(tok[1], tok[2])
        elif self.at("@"):
            self.next(); t2 = self.next(); self.ref(t2[1], t2[2])
        elif self.at("("):
            self.next(); self.expression(); self.expect(")")
        elif self.at("["):
            if self.is_record_literal(): self.record_literal()
            else: self.field_selector()
        elif self.at("{"):
            self.list_literal()
        elif self.at("..."): self.next()
        else:
            raise MError(f"unexpected '{tok[1] or 'end of expression'}' at offset {tok[2]}")
        self.postfix()
    def is_record_literal(self):
        k, depth = self.p + 1, 0
        if self.t[k][1] == "]": return True                           # [] empty record
        while k < len(self.t):
            ty, v, _ = self.t[k]
            if ty == "OP" and v in ("[", "(", "{"): depth += 1
            elif ty == "OP" and v in ("]", ")", "}"):
                if depth == 0: return False
                depth -= 1
            elif ty == "OP" and v == "=" and depth == 0: return True
            elif ty == "OP" and v == "," and depth == 0: return False
            k += 1
        return False
    def record_literal(self):
        self.expect("[")
        names = set(); k = self.p
        self.scopes.append(names)
        while not self.at("]"):
            name = self.gen_ident(); names.add(name); self.expect("="); self.expression()
            if self.at(","): self.next(); continue
            break
        self.expect("]"); self.scopes.pop()
    def field_selector(self):
        self.expect("[")
        if self.at("["):                                              # projection [[a],[b]]
            while True:
                self.expect("["); self.gen_ident(); self.expect("]")
                if self.at(","): self.next(); continue
                break
        else:
            self.gen_ident()
        self.expect("]")
        if self.at("?"): self.next()
    def list_literal(self):
        self.expect("{")
        while not self.at("}"):
            self.expression()
            if self.at(".."): self.next(); self.expression()
            if self.at(","): self.next(); continue
            break
        self.expect("}")
    def postfix(self):
        while True:
            if self.at("["): self.field_selector()
            elif self.at("{"):
                self.next(); self.expression(); self.expect("}")
                if self.at("?"): self.next()
            elif self.at("("):
                self.next()
                while not self.at(")"):
                    self.expression()
                    if self.at(","): self.next(); continue
                    break
                self.expect(")")
            else: return

def extract(root):
    """Yield (query_name, m_source) for every M expression and M partition."""
    sm = glob.glob(os.path.join(root, "*.SemanticModel"))[0]
    out = []
    txt = open(os.path.join(sm, "definition", "expressions.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    for blk in re.split(r"\n(?=expression )", txt):
        m = re.match(r"expression ('(?:[^']|'')+'|[^\s=]+)\s*=\s*(.*)", blk, re.S)
        if not m: continue
        name, rest = m.group(1).strip("'"), m.group(2)
        lines = rest.split("\n")
        body = [lines[0]]
        for l in lines[1:]:
            if re.match(r"\t(lineageTag|annotation|queryGroup|description)\b", l): break
            body.append(l)
        src = "\n".join(l for l in body if l.strip() != "```")
        out.append((name, src))
    for f in glob.glob(os.path.join(sm, "definition", "tables", "*.tmdl")):
        t = open(f, encoding="utf-8").read().replace("\r\n", "\n")
        for pm in re.finditer(r"\tpartition ('(?:[^']|'')+'|\S+) = m\n(.*?)(?=\n\tpartition |\n\tannotation |\Z)", t, re.S):
            blk = pm.group(2)
            if "source =" not in blk: continue
            src = blk.split("source =", 1)[1]
            src = "\n".join(l for l in src.split("\n") if l.strip() != "```")
            out.append(("table:" + os.path.basename(f)[:-5], src))
    names = {n for n, _ in out if not n.startswith("table:")} | {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(sm, "definition", "tables", "*.tmdl"))}
    return out, names

def lint(root):
    items, known = extract(root)
    findings = []
    for name, src in items:
        try:
            p = Parser(src, known); p.document()
            for ident, off in p.unresolved:
                line = src[:off].count("\n") + 1
                findings.append({"query": name, "kind": "unresolved identifier", "detail": f"'{ident}' (line {line})"})
        except MError as e:
            msg = str(e); off = re.search(r"offset (\d+)", msg)
            line = src[:int(off.group(1))].count("\n") + 1 if off else "?"
            findings.append({"query": name, "kind": "syntax", "detail": f"{msg} (line {line})"})
    return items, findings

if __name__ == "__main__":
    items, findings = lint(sys.argv[1])
    res = {"queries_checked": len(items), "findings": findings, "status": "PASS" if not findings else "FAIL"}
    if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], "w"), indent=1)
    print(f"M lint: {len(items)} M queries/partitions parsed, {len(findings)} finding(s) -> {res['status']}")
    for f in findings: print(f"  {f['query']}: {f['kind']}: {f['detail']}")
    sys.exit(0 if not findings else 1)
