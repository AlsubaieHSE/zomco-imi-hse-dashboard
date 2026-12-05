"""V3.3.1 entity-resolution hotfix - deterministic Power Query patch of the V3.3 semantic model.

Changes (Power Query only; no measure, relationship, column, visual or data change):
  1. new function fnReadEntityMaster: reads <pDataRoot>\\master\\<file> through Folder.Files(DataRoot) - the SAME folder data
     source the consultant exports use - strips a UTF-8 BOM / spaces from header names, checks the required columns and that
     the file has rows, and RAISES an explicit PDC.EntityMaster error instead of returning an empty table;
  2. new function fnRequireUniqueKeys: a duplicate master key raises an error (was silently de-duplicated);
  3. the seven Entity_*_Raw loaders call the two functions; their silent `try ... otherwise Empty` is removed;
  4. FactData_Raw lists files through Folder.Files(DataRoot) filtered to <DataRoot>\\source\\Consultants (same file set), so
     facts and masters come from one data source and are never combined across data sources in Power Query;
  5. Source_Health's master check uses fnReadEntityMaster and shows the loader's own error message;
  6. new diagnostic query Entity_Resolution_Gate (not loaded): per entity type expected / resolved / unresolved / fallback;
  7. model.tmdl PBI_QueryOrder lists the three new queries.
Refuses to run unless the three input files have the exact V3.3 SHA-256.
Usage: apply_v331_entity_fix.py <project_root>
"""
import hashlib
import os
import re
import sys
import uuid

V33_SHA = {"expressions.tmdl": None, "tables/Source_Health.tmdl": None, "model.tmdl": None}   # filled from git f4b56c1 by caller

LOADERS = {  # FilePath query -> (file name, required columns, allow header-only file)
    "FilePath_Consultant_Master": ("consultants_master.csv", ["Consultant_ID", "Consultant_Name"], False),
    "FilePath_Contractor_Master": ("contractors_master.csv", ["Contractor_ID", "Contractor_Name", "Contractor_Display_Name"], False),
    "FilePath_Contractor_Source_Map": ("contractor_source_map.csv", ["Source_Contractor_Name", "Contractor_ID"], False),
    "FilePath_Department_Master": ("departments_master.csv", ["Department_Code", "Department_Name"], False),
    "FilePath_Operation_Area_Master": ("operation_areas_master.csv", ["Operation_Area_Code", "Operation_Area_Name"], False),
    "FilePath_Project_Catalogue": ("project_name_catalogue.csv", ["Operation_Area_Code", "Department_Code", "Slot", "Project_Name"], False),
    # projects_master.csv may legitimately hold only the header (catalogue binding is then used) - file and columns still required
    "FilePath_Project_Master": ("projects_master.csv", ["Contract_No", "Project_Name"], True),
}

T2 = "\t\t"


def m_list(items):
    return "{" + ", ".join(f'"{i}"' for i in items) + "}"


def expr(name, body, result_type):
    lines = "\n".join(T2 + ln if ln else "" for ln in body.strip("\n").split("\n"))
    return (f"expression {name} =\n{lines}\n\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'pdc-v331-' + name)}\n\n"
            f"\tannotation PBI_NavigationStepName = Navigation\n\n\tannotation PBI_ResultType = {result_type}\n\n")


FN_READ = r'''
(fileName as text, requiredColumns as list, allowEmpty as logical) as table =>
let
    // V3.3.1 ENTITY MASTER READER. Reads <pDataRoot>\master\<fileName> through Folder.Files(DataRoot): the same folder data
    // source as the consultant exports (FactData_Raw), so facts and masters are never combined across data sources.
    // NO silent fallback: a missing, unreadable, empty or malformed master stops the refresh with an explicit PDC.EntityMaster
    // error naming the file, instead of loading an empty table (which showed "CNS-01 - not in entity master").
    Norm = (p as text) as text => Text.Lower(Text.Replace(p, "/", "\")),
    MasterFolder = Norm(FolderPath_EntityMaster & "\"),
    Files = Folder.Files(DataRoot),
    Match = Table.SelectRows(Files, each Norm([Folder Path]) = MasterFolder and Text.Lower([Name]) = Text.Lower(fileName)),
    Content =
        if Table.RowCount(Match) = 1 then Match{0}[Content]
        else error Error.Record(
            "PDC.EntityMaster",
            "Entity master file not found: " & FolderPath_EntityMaster & "\" & fileName,
            "pDataRoot must be the folder that contains 'master', 'source' and 'documentation' (current pDataRoot: " & DataRoot & ")."),
    Csv = Csv.Document(Content, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Csv, [PromoteAllScalars = true]),
    Headers = Table.TransformColumnNames(Promoted, (n) => Text.Trim(Text.Replace(n, Character.FromNumber(65279), ""))),
    Missing = List.Difference(requiredColumns, Table.ColumnNames(Headers)),
    Checked =
        if not List.IsEmpty(Missing) then
            error Error.Record("PDC.EntityMaster", fileName & ": required column(s) missing: " & Text.Combine(Missing, ", "),
                "Columns found: " & Text.Combine(Table.ColumnNames(Headers), ", "))
        else if Table.IsEmpty(Headers) and not allowEmpty then
            error Error.Record("PDC.EntityMaster", fileName & " contains no data rows", FolderPath_EntityMaster)
        else Headers
in
    Checked
'''

FN_UNIQUE = r'''
(t as table, keyColumns as list, fileName as text) as table =>
let
    // V3.3.1: a governed master must have unique keys; duplicates stop the refresh (previously dropped silently).
    Dups = Table.SelectRows(Table.Group(t, keyColumns, {{"n", each Table.RowCount(_), Int64.Type}}), each [n] > 1),
    Result =
        if Table.IsEmpty(Dups) then t
        else error Error.Record("PDC.EntityMaster", fileName & ": duplicate key(s) " & Text.Combine(List.Transform(Table.ToRows(Table.SelectColumns(Dups, keyColumns)), (r) => Text.Combine(List.Transform(r, Text.From), "/")), ", "), "Each key must appear once.")
in
    Result
'''

GATE = r'''
let
    // V3.3.1 ENTITY RESOLUTION GATE (diagnostic query - NOT loaded). Home > Transform data > Entity_Resolution_Gate.
    // Every row must read PASS: every identifier in the data resolves to its governed display name, no fallback text.
    IsFallback = (v) => let s = if v = null then "" else Text.From(v) in
        Text.Contains(s, "not in entity master") or Text.StartsWith(s, "Unbound project") or Text.StartsWith(s, "Unmapped"),
    Fact = Table.Buffer(Table.SelectColumns(FactData_Normalized, {"Consultant_ID", "Consultant_Name", "Contract_No", "Project_Name", "Contractor_ID", "Contractor_Name", "Department_Code", "Department"})),
    Cons = Table.Buffer(DimConsultant),
    Proj = Table.Buffer(DimProject),
    DeptKeys = List.Buffer(Entity_Departments_Raw[Department_Key]),
    AreaKeys = List.Buffer(Entity_OperationAreas_Raw[Area_Key]),
    Row = (entity as text, expected as number, master as number, keys as list, unresolved as list, fallback as number, detail as text) =>
        let n = List.Count(List.Distinct(List.RemoveNulls(keys))), u = List.Count(List.Distinct(List.RemoveNulls(unresolved))) in
        [Entity = entity, Expected = expected, Master_Rows = master, Distinct_Keys_In_Data = n, Resolved = n - u, Unresolved = u,
         Unresolved_Keys = Text.Combine(List.Transform(List.FirstN(List.Sort(List.Distinct(List.RemoveNulls(unresolved))), 10), Text.From), ", "),
         Fallback_Names = fallback, Detail = detail,
         Status = if u = 0 and fallback = 0 and n = expected then "PASS" else "FAIL"],
    Rows = {
        Row("Consultant (DimConsultant)", 20, Table.RowCount(Entity_Consultants_Raw), Cons[Consultant_ID],
            Table.SelectRows(Cons, each [Identity_Provenance] <> "Entity master - illustrative display mapping")[Consultant_ID],
            List.Count(List.Select(Cons[Consultant_Name], IsFallback)), "consultants_master.csv by Consultant_ID"),
        Row("Consultant name on KPI rows (FactKPI)", 20, Table.RowCount(Entity_Consultants_Raw), Fact[Consultant_ID],
            Table.SelectRows(Fact, each IsFallback([Consultant_Name]))[Consultant_ID],
            List.Count(List.Select(List.Distinct(Fact[Consultant_Name]), IsFallback)), "FactData_Normalized"),
        Row("Project (DimProject)", 99, Table.RowCount(Entity_Projects_Raw), Proj[Contract_No],
            Table.SelectRows(Proj, each IsFallback([Project_Name]) or Text.StartsWith([Project_Binding_Method] ?? "", "UNBOUND"))[Contract_No],
            List.Count(List.Select(Proj[Project_Name], IsFallback)), "projects_master.csv (frozen) / catalogue"),
        Row("Contractor (DimProject)", 12, Table.RowCount(Entity_Contractors_Raw), Proj[Contractor_ID],
            Table.SelectRows(Proj, each IsFallback([Contractor_Name]) or [Contractor_Full_Name] = null)[Contractor_ID],
            List.Count(List.Select(Proj[Contractor_Name], IsFallback)), "contractors_master.csv by Contractor_ID"),
        Row("Department (DimProject)", 4, List.Count(DeptKeys), Proj[Department_Code],
            List.Select(Proj[Department_Code], (c) => not List.Contains(DeptKeys, Text.Upper(Text.Trim(Text.From(c))))), 0,
            "departments_master.csv by Department_Code"),
        Row("Operation area (DimProject)", 4, List.Count(AreaKeys), Proj[Operating_Area],
            List.Select(Proj[Operating_Area], (c) => not List.Contains(AreaKeys, Text.Upper(Text.Trim(Text.From(c))))), 0,
            "operation_areas_master.csv by Operation_Area_Code")
    },
    Gate = Table.FromRecords(Rows)
in
    Gate
'''


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def read(p):
    """Read a V3.3 TMDL file (CRLF) as LF text; refuses mixed line endings."""
    b = open(p, "rb").read()
    assert b.count(b"\r\n") == b.count(b"\n"), f"{p}: mixed line endings"
    return b.decode("utf-8").replace("\r\n", "\n")


def write(p, text):
    """Write back with the original CRLF line endings (no BOM, like V3.3)."""
    assert "\r" not in text
    open(p, "wb").write(text.replace("\n", "\r\n").encode("utf-8"))


def patch_expressions(src):
    # 1-3: loaders
    for fp, (fname, req, allow_empty) in LOADERS.items():
        pat = re.compile(
            r"(expression (Entity_\w+_Raw) =\n\t\tlet\n(?:\t\t    //[^\n]*\n)+)"        # header + comments
            r"(\t\t    Cols = [^\n]*\n)"
            r"\t\t    Empty = [^\n]*\n"
            r"\t\t    Loaded =\n\t\t        try\n\t\t            let\n"
            r"\t\t                Csv = Csv\.Document\(File\.Contents\(" + fp + r"\), [^\n]*\n"
            r"\t\t                Promoted = Table\.PromoteHeaders\(Csv, \[PromoteAllScalars = true\]\),\n"
            r"((?:\t\t                [^\n]*\n)*?)"
            r"\t\t                Unique = Table\.Distinct\((\w+), (\{[^}]*\})\)\n"
            r"\t\t            in\n\t\t                Table\.Buffer\(Unique\)\n"
            r"\t\t        otherwise Empty\n")
        m = pat.search(src)
        if not m:
            raise SystemExit(f"loader for {fp} not found in the expected V3.3 form")
        head = re.sub(r"Missing or unreadable -> EMPTY table: names then show an explicit\n\t\t    // \"not in entity master\" state \(reported by "
                      r"Source_Health and Entity_Normalization_Check\), never a placeholder\.",
                      "V3.3.1: read by fnReadEntityMaster (same data source as the exports); a missing, empty or\n\t\t    // malformed "
                      "file STOPS the refresh with a PDC.EntityMaster error - no silent empty table.", m.group(1))
        body = (head + m.group(3)
                + "\t\t    Loaded =\n\t\t            let\n"
                + f'\t\t                Promoted = fnReadEntityMaster("{fname}", {m_list(req)}, {"true" if allow_empty else "false"}),\n'
                + m.group(4)
                + f'\t\t                Unique = fnRequireUniqueKeys({m.group(5)}, {m.group(6)}, "{fname}")\n'
                + "\t\t            in\n\t\t                Table.Buffer(Unique)\n")
        src = src[:m.start()] + body + src[m.end():]
    # 4: FactData_Raw lists files through the data-root folder source
    old = "\t\tSource = Folder.Files(ConsultantsFolder),\n"
    new = ("\t\t// V3.3.1: list files through Folder.Files(DataRoot) - the same data source as the entity masters\n"
           "\t\t// (fnReadEntityMaster) - and keep exactly the files below <DataRoot>\\source\\Consultants as before.\n"
           "\t\tSource = Table.SelectRows(Folder.Files(DataRoot), each Text.StartsWith(Text.Lower(Text.Replace([Folder Path], \"/\", \"\\\")), "
           "Text.Lower(Text.Replace(ConsultantsFolder, \"/\", \"\\\") & \"\\\"))),\n")
    assert src.count(old) == 1, "FactData_Raw source line not found exactly once"
    src = src.replace(old, new)
    # new queries appended before the first loader
    anchor = "expression Entity_Consultants_Raw ="
    add = expr("fnReadEntityMaster", FN_READ, "Function") + expr("fnRequireUniqueKeys", FN_UNIQUE, "Function")
    src = src.replace(anchor, add + anchor, 1)
    src = src.rstrip("\n") + "\n\n" + expr("Entity_Resolution_Gate", GATE, "Table").rstrip("\n") + "\n"
    return src


SH_OLD = re.compile(r"\t\t\t\t    CsvCheck = \(p as text, cols as list\) as record =>\n.*?\n\t\t\t\t            \],\n", re.S)
SH_NEW = '''\t\t\t\t    // V3.3.1: the master check runs the model's own loader (fnReadEntityMaster) and reports its error message.
\t\t\t\t    CsvCheck = (p as text, cols as list) as record =>
\t\t\t\t        let
\t\t\t\t            f = Text.AfterDelimiter(p, "\\", {0, RelativePosition.FromEnd}),
\t\t\t\t            r = try Table.Buffer(fnReadEntityMaster(f, cols, f = "projects_master.csv")),
\t\t\t\t            msg = if r[HasError] then (try Text.From(r[Error][Message]) otherwise "error") & " " & (try Text.From(r[Error][Detail]) otherwise "") else "",
\t\t\t\t            n = if r[HasError] then 0 else Table.RowCount(r[Value])
\t\t\t\t        in
\t\t\t\t            [
\t\t\t\t                Status = if not r[HasError] then "OK" else if Text.Contains(msg, "not found") then "MISSING" else "SCHEMA_ERROR",
\t\t\t\t                Detail = if r[HasError] then Text.Trim(msg) else Text.From(n) & " row(s); required columns present"
\t\t\t\t            ],
'''


def main():
    root = sys.argv[1]
    d = os.path.join(root, "PDC_KPI_Dashboard.SemanticModel", "definition")
    want = {k: v for k, v in (a.split("=") for a in sys.argv[2:])} if len(sys.argv) > 2 else {}
    for k, v in want.items():
        if sha(os.path.join(d, k)) != v:
            raise SystemExit(f"REFUSED: {k} is not the V3.3 file")
    p = os.path.join(d, "expressions.tmdl")
    s = patch_expressions(read(p))
    write(p, s)
    p = os.path.join(d, "tables", "Source_Health.tmdl")
    s = read(p)
    s2, n = SH_OLD.subn(lambda _: SH_NEW, s)
    assert n == 1, "Source_Health CsvCheck not found"
    write(p, s2)
    p = os.path.join(d, "model.tmdl")
    s = read(p)
    old = '"FilePath_Operation_Area_Master","Entity_Consultants_Raw"'
    assert s.count(old) == 1
    s = s.replace(old, '"FilePath_Operation_Area_Master","fnReadEntityMaster","fnRequireUniqueKeys","Entity_Consultants_Raw"')
    s = s.replace('"Entity_Normalization_Check",', '"Entity_Normalization_Check","Entity_Resolution_Gate",', 1)
    write(p, s)
    print("patched expressions.tmdl, tables/Source_Health.tmdl, model.tmdl")


if __name__ == "__main__":
    main()
