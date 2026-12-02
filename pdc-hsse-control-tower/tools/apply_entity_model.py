"""V2.4.1 ENTITY MASTER NORMALIZATION - semantic-model changes (Power Query / TMDL only; no report geometry).

Applies, once (refuses to run twice):
  expressions.tmdl  + FolderPath_EntityMaster and one path per master file (all derived from pDataRoot)
                    + Entity_*_Raw readers (never fail; empty table when a file is missing)
                    + fnNormalizeContractors / fnNormalizeDepartments (shared governed logic)
                    + FactData_Normalized (fact rows with governed names; grain and values untouched)
                    + Entity_Project_Master / Entity_Master_Review / Entity_Normalization_Check (diagnostics, NOT loaded)
                    - Consultant_Master_Raw (replaced by Entity_Consultants_Raw)
  DimConsultant / DimProject   partitions rebuilt on the master (existing columns + lineage tags kept, columns added)
  FactKPI                      Source = FactData_Normalized (+5 traceability/identifier columns)
  model.tmdl                   query order
"""
import os, re, sys, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF = os.path.join(ROOT, "PDC_KPI_Dashboard.SemanticModel", "definition")
U = lambda: str(uuid.uuid4())

def rd(p): return open(os.path.join(DEF, p), encoding="utf-8").read().replace("\r\n", "\n")
def wr(p, s): open(os.path.join(DEF, p), "w", newline="").write(s.replace("\r\n", "\n").replace("\n", "\r\n"))
def ind(text, n): return "\n".join(("\t" * n + l) if l.strip() else "" for l in text.strip("\n").split("\n"))
def mlist(xs): return "{" + ", ".join(f'"{x}"' for x in xs) + "}"

def expr_block(name, m, result_type, multi=True):
    body = f"expression {name} =\n{ind(m, 2)}" if multi else f"expression {name} = {m}"
    return f"{body}\n\tlineageTag: {U()}\n\n\tannotation PBI_NavigationStepName = Navigation\n\n\tannotation PBI_ResultType = {result_type}\n\n"

# ------------------------------------------------------------------ paths (all derived from pDataRoot via DataRoot)
PATHS = [("FilePath_Contractor_Master", "contractors_master.csv"), ("FilePath_Contractor_Source_Map", "contractor_source_map.csv"),
         ("FilePath_Project_Catalogue", "project_name_catalogue.csv"), ("FilePath_Project_Master", "projects_master.csv"),
         ("FilePath_Department_Master", "departments_master.csv"), ("FilePath_Operation_Area_Master", "operation_areas_master.csv")]

# ------------------------------------------------------------------ master readers
READERS = [
    ("Entity_Consultants_Raw", "FilePath_Consultant_Master", "consultants_master.csv", "consultants (individual persons, owner-approved illustrative names)",
     ["Consultant_ID", "Consultant_Name", "Consultant_Display_Name", "Consultant_Short_Name", "Consultant_Company", "Entity_Source_Type", "Identity_Verification_Status"],
     "[Consultant_ID] <> null", [("Consultant_Key", "Text.Upper([Consultant_ID])")], ["Consultant_Key"], None),
    ("Entity_Contractors_Raw", "FilePath_Contractor_Master", "contractors_master.csv", "contractors (FICTIONAL names for the synthetic dataset)",
     ["Contractor_ID", "Contractor_Name", "Contractor_Display_Name", "Contractor_Short_Name", "Entity_Source_Type", "Fictional_Name", "Reference_Assignment"],
     "[Contractor_ID] <> null", [("Contractor_Key", "Text.Upper([Contractor_ID])")], ["Contractor_Key"], None),
    ("Entity_ContractorSourceMap_Raw", "FilePath_Contractor_Source_Map", "contractor_source_map.csv", "exported contractor name -> Contractor_ID",
     ["Source_Contractor_Name", "Contractor_ID"], "[Source_Contractor_Name] <> null and [Contractor_ID] <> null",
     [("Source_Key", "Text.Upper([Source_Contractor_Name])")], ["Source_Key"], None),
    ("Entity_Departments_Raw", "FilePath_Department_Master", "departments_master.csv", "department display labels (codes preserved)",
     ["Department_Code", "Department_Name", "Department_Short_Name", "Entity_Source_Type"], "[Department_Code] <> null",
     [("Department_Key", "Text.Upper([Department_Code])")], ["Department_Key"], None),
    ("Entity_OperationAreas_Raw", "FilePath_Operation_Area_Master", "operation_areas_master.csv", "Operation Area names (codes preserved)",
     ["Operation_Area_Code", "Operation_Area_Name", "Operation_Area_Short_Name", "Entity_Source_Type"], "[Operation_Area_Code] <> null",
     [("Area_Key", "Text.Upper([Operation_Area_Code])")], ["Area_Key"], None),
    ("Entity_ProjectCatalogue_Raw", "FilePath_Project_Catalogue", "project_name_catalogue.csv", "illustrative project names per Operation Area x Department x slot",
     ["Operation_Area_Code", "Department_Code", "Slot", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Entity_Source_Type"],
     "[Operation_Area_Code] <> null and [Department_Code] <> null and [Slot] <> null and [Project_Name] <> null",
     [("Area_Key", "Text.Upper([Operation_Area_Code])"), ("Dept_Key", "Text.Upper([Department_Code])")], ["Area_Key", "Dept_Key", "Slot"], "Slot"),
    ("Entity_Projects_Raw", "FilePath_Project_Master", "projects_master.csv", "FROZEN Contract_No -> project bindings (take precedence over the catalogue)",
     ["Contract_No", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Project_Status", "Entity_Source_Type"],
     "[Contract_No] <> null and [Project_Name] <> null", [("Contract_Key", "[Contract_No]")], ["Contract_Key"], None),
]

def reader_m(desc, file, cols, path, notnull, keys, distinct, int_col):
    added = [k for k, _ in keys]
    steps, prev = [], "Keyed"
    if int_col:
        steps.append(f'Typed = Table.TransformColumnTypes(Keyed, {{{{"{int_col}", Int64.Type}}}}),'); prev = "Typed"
    for i, (k, e) in enumerate(keys, 1):
        steps.append(f'WithKey{i} = Table.AddColumn({prev}, "{k}", each {e}, type text),'); prev = f"WithKey{i}"
    step_txt = "\n".join("                " + s for s in steps)
    return f"""let
    // V2.4.1 ENTITY MASTER - {desc}
    // Governed file <pDataRoot>\\master\\{file}. Missing or unreadable -> EMPTY table: names then show an explicit
    // "not in entity master" state (reported by Source_Health and Entity_Normalization_Check), never a placeholder.
    Cols = {mlist(cols)},
    Empty = #table(Cols & {mlist(added)}, {{}}),
    Loaded =
        try
            let
                Csv = Csv.Document(File.Contents({path}), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
                Promoted = Table.PromoteHeaders(Csv, [PromoteAllScalars = true]),
                Selected = Table.SelectColumns(Promoted, Cols, MissingField.UseNull),
                Cleaned = Table.TransformColumns(Selected, List.Transform(Cols, (c) => {{c, (v) => let t = if v = null then "" else Text.Trim(Text.From(v)) in if t = "" then null else t, type nullable text}})),
                Keyed = Table.SelectRows(Cleaned, each {notnull}),
{step_txt}
                Unique = Table.Distinct({prev}, {mlist(distinct)})
            in
                Table.Buffer(Unique)
        otherwise Empty
in
    Loaded"""

FN_CONTRACTORS = r'''(t as table) as table =>
let
    // V2.4.1 CONTRACTOR IDENTITY (shared by DimProject and FactData_Normalized). Input: Contractor_Name_Source, Source_Contractor_ID.
    // Contractor_ID precedence: 1) Contractor_ID carried by the export (preserved), 2) contractor_source_map.csv,
    // 3) rule on the exported placeholder suffix ("Demo Contractor A" -> CTR-01, "... 07" -> CTR-07).
    // Display names come ONLY from contractors_master.csv (fictional names for synthetic data); the real-company
    // reference list is never joined to performance data.
    Keyed = Table.AddColumn(t, "Contractor_Source_Key", each Text.Upper(Text.Trim(if [Contractor_Name_Source] = null then "" else Text.From([Contractor_Name_Source]))), type text),
    MapJoined = Table.NestedJoin(Keyed, {"Contractor_Source_Key"}, Entity_ContractorSourceMap_Raw, {"Source_Key"}, "ContractorMap", JoinKind.LeftOuter),
    MapExpanded = Table.ExpandTableColumn(MapJoined, "ContractorMap", {"Contractor_ID"}, {"Map_Contractor_ID"}),
    RuleId = Table.AddColumn(MapExpanded, "Rule_Contractor_ID", each
        let
            last = List.Last(Text.Split([Contractor_Source_Key], " ")),
            n = if Text.Length(last) = 1 and last >= "A" and last <= "Z" then Character.ToNumber(last) - 64
                else try Number.From(last) otherwise null
        in
            if n = null or n < 1 or n > 99 or Number.RoundDown(n) <> n then null else "CTR-" & Text.PadStart(Text.From(n), 2, "0"),
        type nullable text),
    WithId = Table.AddColumn(RuleId, "Contractor_ID", each
        if [Contractor_Source_Key] = "" then null
        else if [Source_Contractor_ID] <> null and Text.Trim(Text.From([Source_Contractor_ID])) <> "" then Text.Trim(Text.From([Source_Contractor_ID]))
        else [Map_Contractor_ID] ?? [Rule_Contractor_ID],
        type nullable text),
    Method = Table.AddColumn(WithId, "Contractor_Binding_Method", each
        if [Contractor_Source_Key] = "" then null
        else if [Source_Contractor_ID] <> null and Text.Trim(Text.From([Source_Contractor_ID])) <> "" then "Source Contractor_ID (preserved)"
        else if [Map_Contractor_ID] <> null then "contractor_source_map.csv"
        else if [Rule_Contractor_ID] <> null then "Rule: exported suffix -> CTR-nn"
        else "UNMAPPED",
        type nullable text),
    IdKeyed = Table.AddColumn(Method, "Contractor_Key", each Text.Upper(if [Contractor_ID] = null then "" else [Contractor_ID]), type text),
    MasterJoined = Table.NestedJoin(IdKeyed, {"Contractor_Key"}, Entity_Contractors_Raw, {"Contractor_Key"}, "ContractorMaster", JoinKind.LeftOuter),
    MasterExpanded = Table.ExpandTableColumn(MasterJoined, "ContractorMaster",
        {"Contractor_Name", "Contractor_Display_Name", "Contractor_Short_Name", "Entity_Source_Type"},
        {"Contractor_Full_Name", "M_Contractor_Display", "M_Contractor_Short", "Contractor_Entity_Source_Type"}),
    Display = Table.AddColumn(MasterExpanded, "Contractor_Name", each
        if [Contractor_Source_Key] = "" then null
        else if [M_Contractor_Display] <> null then [M_Contractor_Display]
        else if [Contractor_ID] <> null then [Contractor_ID] & " - not in entity master"
        else "Unmapped contractor - see Entity_Master_Review",
        type nullable text),
    Short = Table.AddColumn(Display, "Contractor_Short_Name", each [M_Contractor_Short] ?? [Contractor_Name], type nullable text),
    Tidy = Table.RemoveColumns(Short, {"Contractor_Source_Key", "Map_Contractor_ID", "Rule_Contractor_ID", "Contractor_Key", "M_Contractor_Display", "M_Contractor_Short", "Source_Contractor_ID"})
in
    Tidy'''

FN_DEPARTMENTS = r'''(t as table) as table =>
let
    // V2.4.1 DEPARTMENT LABEL (shared by DimProject and FactData_Normalized). Input: Department_Code (preserved).
    // Label from departments_master.csv; a code missing from the master keeps the code as its label (reported, never invented).
    Keyed = Table.AddColumn(t, "Department_Key", each Text.Upper(Text.Trim(if [Department_Code] = null then "" else Text.From([Department_Code]))), type text),
    Joined = Table.NestedJoin(Keyed, {"Department_Key"}, Entity_Departments_Raw, {"Department_Key"}, "DepartmentMaster", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "DepartmentMaster", {"Department_Name", "Department_Short_Name"}, {"M_Department_Name", "M_Department_Short"}),
    Label = Table.AddColumn(Expanded, "Department", each if [Department_Code] = null then null else [M_Department_Name] ?? Text.From([Department_Code]), type nullable text),
    Short = Table.AddColumn(Label, "Department_Short_Name", each [M_Department_Short] ?? [Department], type nullable text),
    Tidy = Table.RemoveColumns(Short, {"Department_Key", "M_Department_Name", "M_Department_Short"})
in
    Tidy'''

FACT_NORMALIZED = r'''let
    // V2.4.1 ENTITY NORMALIZATION of the consultant exports (used by FactKPI).
    // Only DISPLAY NAMES change. Grain, keys (Record_Key, Contract_No, Consultant_ID), KPI values, targets, weeks and the
    // Operation Area / Department / consultant / contractor ASSIGNMENTS are untouched; every lookup is a left join on a
    // de-duplicated key, so no row can be added or lost. The as-exported names are kept in *_Name_Source columns.
    Source = FactData_Raw,
    WithSourceId = if Table.HasColumns(Source, "Contractor_ID") then Table.RenameColumns(Source, {{"Contractor_ID", "Source_Contractor_ID"}}) else Table.AddColumn(Source, "Source_Contractor_ID", each null, type nullable text),
    Traced = Table.RenameColumns(WithSourceId, {{"Consultant_Name", "Consultant_Name_Source"}, {"Project_Name", "Project_Name_Source"}, {"Contractor_Name", "Contractor_Name_Source"}, {"Department", "Department_Code"}}),
    // consultant = individual person, by Consultant_ID
    ConsultantKeyed = Table.AddColumn(Traced, "Consultant_Key", each Text.Upper(Text.Trim(if [Consultant_ID] = null then "" else Text.From([Consultant_ID]))), type text),
    ConsultantJoined = Table.NestedJoin(ConsultantKeyed, {"Consultant_Key"}, Entity_Consultants_Raw, {"Consultant_Key"}, "ConsultantMaster", JoinKind.LeftOuter),
    ConsultantExpanded = Table.ExpandTableColumn(ConsultantJoined, "ConsultantMaster", {"Consultant_Name"}, {"M_Consultant_Name"}),
    ConsultantNamed = Table.AddColumn(ConsultantExpanded, "Consultant_Name", each if [Consultant_Key] = "" then null else [M_Consultant_Name] ?? (Text.From([Consultant_ID]) & " - not in entity master"), type nullable text),
    // project name = the SAME governed binding as DimProject (one name per Contract_No)
    ProjectJoined = Table.NestedJoin(ConsultantNamed, {"Contract_No"}, Table.SelectColumns(DimProject, {"Contract_No", "Project_Name"}), {"Contract_No"}, "ProjectMaster", JoinKind.LeftOuter),
    ProjectNamed = Table.ExpandTableColumn(ProjectJoined, "ProjectMaster", {"Project_Name"}, {"Project_Name"}),
    // contractor and department: same governed functions as DimProject
    WithContractor = fnNormalizeContractors(ProjectNamed),
    WithDepartment = fnNormalizeDepartments(WithContractor),
    Tidy = Table.RemoveColumns(WithDepartment, {"Consultant_Key", "M_Consultant_Name", "Department_Short_Name", "Contractor_Full_Name", "Contractor_Short_Name", "Contractor_Entity_Source_Type", "Contractor_Binding_Method"})
in
    Tidy'''

DIMPROJECT = r'''let
    // V2.4.1 ENTITY NORMALIZATION - one row per Contract_No (key unchanged). Operation Area and Department
    // ASSIGNMENTS are taken from the export exactly as before; only display names come from the governed master.
    // Project name: frozen row in projects_master.csv if present, otherwise the next free slot of
    // project_name_catalogue.csv for the contract's Operation Area x Department, ranked by Contract_No.
    Source = FactData_Raw,
    WithSourceId = if Table.HasColumns(Source, "Contractor_ID") then Table.RenameColumns(Source, {{"Contractor_ID", "Source_Contractor_ID"}}) else Table.AddColumn(Source, "Source_Contractor_ID", each null, type nullable text),
    Selected = Table.SelectColumns(WithSourceId, {"Contract_No", "Project_Name", "Operating_Area", "Department", "Contractor_Name", "Source_Contractor_ID", "Consultant_ID"}, MissingField.UseNull),
    NonBlankKey = Table.SelectRows(Selected, each [Contract_No] <> null and Text.Trim([Contract_No]) <> ""),
    Grouped = Table.Group(
        NonBlankKey,
        {"Contract_No"},
        {
            {"Project_Name_Source", each List.Min(List.RemoveNulls([Project_Name])), type nullable text},
            {"Operating_Area", each List.Min(List.RemoveNulls([Operating_Area])), type nullable text},
            {"Department_Code", each List.Min(List.RemoveNulls([Department])), type nullable text},
            {"Contractor_Name_Source", each List.Min(List.RemoveNulls([Contractor_Name])), type nullable text},
            {"Source_Contractor_ID", each List.Min(List.RemoveNulls([Source_Contractor_ID])), type any},
            {"Primary_Consultant_ID", each List.Min(List.RemoveNulls([Consultant_ID])), type nullable text},
            {"Consultant_Assignment_Count", each List.Count(List.Distinct(List.RemoveNulls([Consultant_ID]))), Int64.Type},
            {
                "Attribute_Variant_Count",
                each List.Max({
                    List.Count(List.Distinct(List.RemoveNulls([Project_Name]))),
                    List.Count(List.Distinct(List.RemoveNulls([Operating_Area]))),
                    List.Count(List.Distinct(List.RemoveNulls([Department]))),
                    List.Count(List.Distinct(List.RemoveNulls([Contractor_Name])))
                }),
                Int64.Type
            }
        }
    ),
    Contracts = Table.Buffer(Grouped),
    WithContractKey = Table.AddColumn(Contracts, "Contract_Key", each Text.Trim([Contract_No]), type text),
    WithAreaKey = Table.AddColumn(WithContractKey, "Area_Key", each Text.Upper(Text.Trim(if [Operating_Area] = null then "" else [Operating_Area])), type text),
    WithKeys = Table.AddColumn(WithAreaKey, "Dept_Key", each Text.Upper(Text.Trim(if [Department_Code] = null then "" else [Department_Code])), type text),
    // 1) frozen bindings
    Frozen = Entity_Projects_Raw,
    FrozenNames = List.Buffer(List.RemoveNulls(Frozen[Project_Name])),
    FrozenJoined = Table.NestedJoin(WithKeys, {"Contract_Key"}, Frozen, {"Contract_Key"}, "FrozenProject", JoinKind.LeftOuter),
    Flagged = Table.AddColumn(FrozenJoined, "Is_Frozen", each not Table.IsEmpty([FrozenProject]), type logical),
    FrozenRows = Table.ExpandTableColumn(Table.SelectRows(Flagged, each [Is_Frozen]), "FrozenProject",
        {"Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Project_Status", "Entity_Source_Type"},
        {"Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Project_Status", "Project_Entity_Source_Type"}),
    FrozenDone = Table.AddColumn(FrozenRows, "Project_Binding_Method", each "Frozen: projects_master.csv", type text),
    // 2) catalogue binding for every other contract (deterministic: rank by Contract_No within Operation Area x Department)
    Catalogue = Entity_ProjectCatalogue_Raw,
    CatalogueDepts = List.Buffer(List.Distinct(Catalogue[Dept_Key])),
    OpenRows = Table.RemoveColumns(Table.SelectRows(Flagged, each not [Is_Frozen]), {"FrozenProject"}),
    WithGroup = Table.AddColumn(OpenRows, "Group_Dept_Key", each if List.Contains(CatalogueDepts, [Dept_Key]) then [Dept_Key] else "*", type text),
    RankedGroups = Table.Group(WithGroup, {"Area_Key", "Group_Dept_Key"}, {{"Rows", each Table.AddIndexColumn(Table.Sort(_, {{"Contract_Key", Order.Ascending}}), "Slot", 1, 1, Int64.Type), type table}}),
    Ranked = if Table.IsEmpty(RankedGroups) then Table.AddColumn(WithGroup, "Slot", each null, Int64.Type) else Table.Combine(RankedGroups[Rows]),
    CatalogueFree = Table.SelectRows(Catalogue, each not List.Contains(FrozenNames, [Project_Name])),
    CatalogueGroups = Table.Group(CatalogueFree, {"Area_Key", "Dept_Key"}, {{"Rows", each Table.AddIndexColumn(Table.Sort(_, {{"Slot", Order.Ascending}}), "Free_Slot", 1, 1, Int64.Type), type table}}),
    CatalogueIndexed = if Table.IsEmpty(CatalogueGroups) then Table.AddColumn(CatalogueFree, "Free_Slot", each null, Int64.Type) else Table.Combine(CatalogueGroups[Rows]),
    BoundJoined = Table.NestedJoin(Ranked, {"Area_Key", "Group_Dept_Key", "Slot"}, CatalogueIndexed, {"Area_Key", "Dept_Key", "Free_Slot"}, "CatalogueProject", JoinKind.LeftOuter),
    BoundRows = Table.ExpandTableColumn(BoundJoined, "CatalogueProject",
        {"Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Entity_Source_Type"},
        {"Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level", "Project_Entity_Source_Type"}),
    BoundStatus = Table.AddColumn(BoundRows, "Project_Status", each null, type nullable text),
    BoundDone = Table.AddColumn(BoundStatus, "Project_Binding_Method", each
        if [Project_Name] = null then "UNBOUND - no catalogue slot for " & [Area_Key] & " / " & [Group_Dept_Key]
        else "Catalogue: " & [Area_Key] & " / " & [Group_Dept_Key] & " slot " & Text.From([Slot]),
        type text),
    Projects = Table.Combine({Table.RemoveColumns(FrozenDone, {"Is_Frozen"}), Table.RemoveColumns(BoundDone, {"Is_Frozen", "Group_Dept_Key", "Slot"})}),
    NameFinal = Table.AddColumn(Projects, "Project_Name_V", each [Project_Name] ?? ("Unbound project " & [Contract_No]), type text),
    ShortFinal = Table.AddColumn(NameFinal, "Project_Short_Name_V", each [Project_Short_Name] ?? [Project_Name_V], type text),
    StatusFinal = Table.AddColumn(ShortFinal, "Project_Status_V", each [Project_Status] ?? "Not in source", type text),
    Named = Table.RenameColumns(
        Table.RemoveColumns(StatusFinal, {"Project_Name", "Project_Short_Name", "Project_Status"}),
        {{"Project_Name_V", "Project_Name"}, {"Project_Short_Name_V", "Project_Short_Name"}, {"Project_Status_V", "Project_Status"}}),
    // 3) contractor, department and Operation Area names (governed; IDs and codes preserved)
    WithContractor = fnNormalizeContractors(Named),
    WithDepartment = fnNormalizeDepartments(WithContractor),
    AreaJoined = Table.NestedJoin(WithDepartment, {"Area_Key"}, Entity_OperationAreas_Raw, {"Area_Key"}, "AreaMaster", JoinKind.LeftOuter),
    AreaExpanded = Table.ExpandTableColumn(AreaJoined, "AreaMaster", {"Operation_Area_Name"}, {"M_Area_Name"}),
    AreaNamed = Table.AddColumn(AreaExpanded, "Operation_Area_Name", each if [Operating_Area] = null then null else [M_Area_Name] ?? [Operating_Area], type nullable text),
    Verified = Table.AddColumn(AreaNamed, "Project_Verification_Status", each "Illustrative name (entity master) - not a verified contract", type text),
    Final = Table.SelectColumns(Verified, {
        "Contract_No", "Project_Name", "Operating_Area", "Department", "Contractor_Name", "Primary_Consultant_ID",
        "Consultant_Assignment_Count", "Attribute_Variant_Count", "Project_Verification_Status",
        "Department_Code", "Department_Short_Name", "Operation_Area_Name", "Contractor_ID", "Contractor_Full_Name",
        "Contractor_Short_Name", "Contractor_Entity_Source_Type", "Contractor_Binding_Method", "Project_Short_Name",
        "Site_Location", "Project_Type", "Voltage_Level", "Project_Status", "Project_Entity_Source_Type",
        "Project_Binding_Method", "Project_Name_Source", "Contractor_Name_Source"}),
    Unique = Table.Distinct(Final, {"Contract_No"})
in
    Unique'''

DIMCONSULTANT = r'''let
    // V2.4.1 ENTITY NORMALIZATION - a consultant is an INDIVIDUAL PERSON. Names come only from consultants_master.csv by
    // Consultant_ID (key and consultant-to-project assignments unchanged). Company only from the master (never inferred).
    Source = FactData_Raw,
    Selected = Table.SelectColumns(Source, {"Consultant_ID", "Consultant_Name"}, MissingField.UseNull),
    NonBlankKey = Table.SelectRows(Selected, each [Consultant_ID] <> null and Text.Trim([Consultant_ID]) <> ""),
    Grouped = Table.Group(
        NonBlankKey,
        {"Consultant_ID"},
        {
            {"Consultant_Name_Source", each List.Min(List.RemoveNulls([Consultant_Name])), type nullable text},
            {"Consultant_Name_Variants", each List.Count(List.Distinct(List.RemoveNulls([Consultant_Name]))), Int64.Type}
        }
    ),
    Keyed = Table.AddColumn(Grouped, "Consultant_Key", each Text.Upper(Text.Trim([Consultant_ID])), type text),
    MasterJoined = Table.NestedJoin(Keyed, {"Consultant_Key"}, Entity_Consultants_Raw, {"Consultant_Key"}, "ConsultantMaster", JoinKind.LeftOuter),
    MasterExpanded = Table.ExpandTableColumn(MasterJoined, "ConsultantMaster",
        {"Consultant_Name", "Consultant_Display_Name", "Consultant_Short_Name", "Consultant_Company", "Entity_Source_Type", "Identity_Verification_Status"},
        {"M_Name", "M_Display", "M_Short", "M_Company", "M_Source_Type", "M_Verification"}),
    HasMaster = Table.AddColumn(MasterExpanded, "Has_Master", each [M_Name] <> null, type logical),
    Named = Table.AddColumn(HasMaster, "Consultant_Name", each [M_Name] ?? ([Consultant_ID] & " - not in entity master"), type text),
    Display = Table.AddColumn(Named, "Consultant_Display_Name", each [M_Display] ?? [Consultant_Name], type text),
    Short = Table.AddColumn(Display, "Consultant_Short_Name", each [M_Short] ?? [Consultant_Name], type text),
    Company = Table.AddColumn(Short, "Consultant_Company", each [M_Company], type nullable text),
    Provenance = Table.AddColumn(Company, "Identity_Provenance", each if [Has_Master] then "Entity master - illustrative display mapping" else "Not in entity master", type text),
    Verification = Table.AddColumn(Provenance, "Identity_Verification_Status", each [M_Verification] ?? "Not verified", type text),
    SourceType = Table.AddColumn(Verification, "Entity_Source_Type", each [M_Source_Type] ?? "Not in entity master", type text),
    // MISMATCH now means a REAL exported name that differs from the master; replaced placeholders are reported separately.
    NameCheck = Table.AddColumn(SourceType, "Master_Name_Check", each
        let
            src = Text.Lower(Text.Trim([Consultant_Name_Source] ?? "")),
            placeholder = List.AnyTrue(List.Transform({"demo", "test", "sample", "placeholder", "dummy"}, (w) => Text.Contains(src, w)))
        in
            if not [Has_Master] then "NO_MASTER_RECORD"
            else if src = "" or src = Text.Lower([M_Name]) then "MATCH"
            else if placeholder then "REPLACED_PLACEHOLDER"
            else "MISMATCH",
        type text),
    Final = Table.SelectColumns(NameCheck, {"Consultant_ID", "Consultant_Name", "Consultant_Company", "Identity_Provenance",
        "Identity_Verification_Status", "Master_Name_Check", "Consultant_Name_Variants", "Consultant_Display_Name",
        "Consultant_Short_Name", "Consultant_Name_Source", "Entity_Source_Type"})
in
    Final'''

PROJECT_MASTER = r'''let
    // V2.4.1 FULL PROJECT MASTER as bound at refresh (diagnostic query - NOT loaded into the model).
    // To FREEZE the names: preview this query, copy the table and save it as <pDataRoot>\master\projects_master.csv.
    // Frozen rows take precedence over the catalogue on every later refresh.
    Base = DimProject,
    Selected = Table.SelectColumns(Base, {"Contract_No", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type",
        "Voltage_Level", "Operating_Area", "Department_Code", "Primary_Consultant_ID", "Contractor_ID", "Project_Status",
        "Project_Entity_Source_Type", "Project_Name_Source", "Project_Binding_Method"}),
    Renamed = Table.RenameColumns(Selected, {{"Operating_Area", "Operation_Area_Code"}, {"Primary_Consultant_ID", "Consultant_ID"}, {"Project_Entity_Source_Type", "Entity_Source_Type"}}),
    Sorted = Table.Sort(Renamed, {{"Operation_Area_Code", Order.Ascending}, {"Department_Code", Order.Ascending}, {"Contract_No", Order.Ascending}})
in
    Sorted'''

MASTER_REVIEW = r'''let
    // V2.4.1 ENTITY MASTER REVIEW (diagnostic query - NOT loaded). One row per entity: as-exported value -> governed value,
    // provenance, binding method and Status (MAPPED / UNMAPPED / COLLISION / PLACEHOLDER_REMAINING).
    IsPlaceholder = (s) => let t = Text.Lower(if s = null then "" else Text.From(s)) in List.AnyTrue(List.Transform({"demo", "test", "sample", "placeholder", "dummy"}, (w) => Text.Contains(t, w))),
    Projects = Table.Buffer(DimProject),
    Consultants = Table.Buffer(DimConsultant),
    C0 = Table.AddColumn(Consultants, "Entity_Type", each "Consultant", type text),
    C1 = Table.SelectColumns(C0, {"Entity_Type", "Consultant_ID", "Consultant_Name_Source", "Consultant_Name", "Consultant_Short_Name", "Entity_Source_Type", "Identity_Provenance"}),
    C = Table.RenameColumns(C1, {{"Consultant_ID", "Entity_Key"}, {"Consultant_Name_Source", "Source_Value"}, {"Consultant_Name", "Normalized_Value"}, {"Consultant_Short_Name", "Short_Value"}, {"Identity_Provenance", "Binding_Method"}}),
    K0 = Table.Distinct(Table.SelectColumns(Projects, {"Contractor_ID", "Contractor_Name_Source", "Contractor_Name", "Contractor_Short_Name", "Contractor_Entity_Source_Type", "Contractor_Binding_Method"})),
    K1 = Table.SelectRows(K0, each [Contractor_Name_Source] <> null),
    K2 = Table.AddColumn(K1, "Entity_Type", each "Contractor", type text),
    K = Table.RenameColumns(K2, {{"Contractor_ID", "Entity_Key"}, {"Contractor_Name_Source", "Source_Value"}, {"Contractor_Name", "Normalized_Value"}, {"Contractor_Short_Name", "Short_Value"}, {"Contractor_Entity_Source_Type", "Entity_Source_Type"}, {"Contractor_Binding_Method", "Binding_Method"}}),
    P0 = Table.AddColumn(Projects, "Entity_Type", each "Project", type text),
    P1 = Table.SelectColumns(P0, {"Entity_Type", "Contract_No", "Project_Name_Source", "Project_Name", "Project_Short_Name", "Project_Entity_Source_Type", "Project_Binding_Method"}),
    P = Table.RenameColumns(P1, {{"Contract_No", "Entity_Key"}, {"Project_Name_Source", "Source_Value"}, {"Project_Name", "Normalized_Value"}, {"Project_Short_Name", "Short_Value"}, {"Project_Entity_Source_Type", "Entity_Source_Type"}, {"Project_Binding_Method", "Binding_Method"}}),
    MasterDepartments = List.Buffer(Entity_Departments_Raw[Department_Key]),
    D0 = Table.Distinct(Table.SelectRows(Table.SelectColumns(Projects, {"Department_Code", "Department", "Department_Short_Name"}), each [Department_Code] <> null)),
    D1 = Table.AddColumn(D0, "Entity_Type", each "Department", type text),
    D2 = Table.AddColumn(D1, "Source_Value", each [Department_Code], type text),
    D3 = Table.AddColumn(D2, "Binding_Method", each if List.Contains(MasterDepartments, Text.Upper(Text.Trim([Department_Code]))) then "departments_master.csv by Department_Code" else "UNMAPPED - code not in departments_master.csv (label = code)", type text),
    D4 = Table.AddColumn(D3, "Entity_Source_Type", each "Governed display label - technical code preserved", type text),
    D = Table.RenameColumns(Table.SelectColumns(D4, {"Entity_Type", "Department_Code", "Source_Value", "Department", "Department_Short_Name", "Entity_Source_Type", "Binding_Method"}), {{"Department_Code", "Entity_Key"}, {"Department", "Normalized_Value"}, {"Department_Short_Name", "Short_Value"}}),
    MasterAreas = List.Buffer(Entity_OperationAreas_Raw[Area_Key]),
    A0 = Table.Distinct(Table.SelectRows(Table.SelectColumns(Projects, {"Operating_Area", "Operation_Area_Name"}), each [Operating_Area] <> null)),
    A1 = Table.AddColumn(A0, "Entity_Type", each "Operation Area", type text),
    A2 = Table.AddColumn(A1, "Source_Value", each [Operating_Area], type text),
    A3 = Table.AddColumn(A2, "Short_Value", each [Operating_Area], type text),
    A4 = Table.AddColumn(A3, "Binding_Method", each if List.Contains(MasterAreas, Text.Upper(Text.Trim([Operating_Area]))) then "operation_areas_master.csv by Operation_Area_Code" else "UNMAPPED - code not in operation_areas_master.csv", type text),
    A5 = Table.AddColumn(A4, "Entity_Source_Type", each "Governed display label - technical code preserved", type text),
    A = Table.RenameColumns(A5, {{"Operating_Area", "Entity_Key"}, {"Operation_Area_Name", "Normalized_Value"}}),
    All = Table.Combine({C, K, P, D, A}),
    SourcesPerKey = Table.Group(All, {"Entity_Type", "Entity_Key"}, {{"Source_Count", each List.Count(List.Distinct(List.RemoveNulls([Source_Value]))), Int64.Type}}),
    Counted = Table.ExpandTableColumn(Table.NestedJoin(All, {"Entity_Type", "Entity_Key"}, SourcesPerKey, {"Entity_Type", "Entity_Key"}, "PerKey", JoinKind.LeftOuter), "PerKey", {"Source_Count"}),
    Status = Table.AddColumn(Counted, "Status", each
        let
            v = if [Normalized_Value] = null then "" else Text.From([Normalized_Value]),
            m = if [Binding_Method] = null then "" else Text.From([Binding_Method])
        in
            if v = "" then "UNMAPPED"
            else if IsPlaceholder(v) then "PLACEHOLDER_REMAINING"
            else if Text.StartsWith(m, "UNMAPPED") or Text.StartsWith(m, "UNBOUND") or Text.Contains(v, "not in entity master") or Text.StartsWith(v, "Unmapped") or Text.StartsWith(v, "Unbound") then "UNMAPPED"
            else if [Entity_Type] = "Contractor" and ([Source_Count] ?? 0) > 1 then "COLLISION - several exported names map to this Contractor_ID"
            else "MAPPED",
        type text),
    Out = Table.SelectColumns(Status, {"Entity_Type", "Entity_Key", "Source_Value", "Normalized_Value", "Short_Value", "Entity_Source_Type", "Binding_Method", "Status"}),
    Sorted = Table.Sort(Out, {{"Entity_Type", Order.Ascending}, {"Entity_Key", Order.Ascending}})
in
    Sorted'''

NORMALIZATION_CHECK = r'''let
    // V2.4.1 DATA INTEGRITY RECONCILIATION (diagnostic query - NOT loaded). Compares the as-exported rows (FactData_Raw)
    // with the normalized rows that FactKPI loads (FactData_Normalized). Every row must read PASS.
    Before = FactData_Raw,
    After = FactData_Normalized,
    Distinct = (l as list) as number => List.Count(List.Distinct(List.RemoveNulls(l))),
    Num = (x) => if x = null then "n/a" else Number.ToText(Number.Round(x, 6)),
    Flag = (b as logical) as text => if b then "PASS" else "FAIL",
    // sums use a relative tolerance: a join may reorder rows and floating-point addition is order-sensitive
    Same = (a, b) as logical => if a = null or b = null then a = b else Number.Abs(a - b) <= 0.000001 * List.Max({1, Number.Abs(a)}),
    Tx = (x) as text => if x = null then "~" else Text.From(x),
    RowPrint = (t as table, cols as list) as list => List.Sort(List.Transform(Table.ToRows(Table.SelectColumns(t, cols)), (r) => Text.Combine(List.Transform(r, Tx), "|"))),
    Placeholders = (l as list) as number => List.Count(List.Select(List.Distinct(List.RemoveNulls(l)), (s) => let t = Text.Lower(Text.From(s)) in List.AnyTrue(List.Transform({"demo", "test", "sample", "placeholder", "dummy"}, (w) => Text.Contains(t, w))))),
    Unmapped = (l as list) as number => List.Count(List.Select(List.Distinct(List.RemoveNulls(l)), (s) => Text.Contains(Text.From(s), "not in entity master") or Text.StartsWith(Text.From(s), "Unmapped") or Text.StartsWith(Text.From(s), "Unbound"))),
    RowsBefore = Table.RowCount(Before),
    RowsAfter = Table.RowCount(After),
    ValuesBefore = List.RemoveNulls(Before[KPI_Value]),
    ValuesAfter = List.RemoveNulls(After[KPI_Value]),
    SumBefore = List.Sum(ValuesBefore),
    SumAfter = List.Sum(ValuesAfter),
    TargetBefore = List.Sum(List.RemoveNulls(Before[Target])),
    TargetAfter = List.Sum(List.RemoveNulls(After[Target])),
    AchievementBefore = List.Sum(List.RemoveNulls(Before[Achievement_Pct])),
    AchievementAfter = List.Sum(List.RemoveNulls(After[Achievement_Pct])),
    WeeksBefore = Table.RowCount(Table.Distinct(Table.SelectColumns(Before, {"Reporting_Year", "Week_No"}))),
    WeeksAfter = Table.RowCount(Table.Distinct(Table.SelectColumns(After, {"Reporting_Year", "Week_No"}))),
    ContractsBefore = Distinct(Before[Contract_No]),
    ContractsAfter = Distinct(After[Contract_No]),
    ConsultantIdsBefore = Distinct(Before[Consultant_ID]),
    ConsultantIdsAfter = Distinct(After[Consultant_ID]),
    AreasBefore = Distinct(Before[Operating_Area]),
    AreasAfter = Distinct(After[Operating_Area]),
    ConsultantNamesBefore = Distinct(Before[Consultant_Name]),
    ConsultantNamesAfter = Distinct(After[Consultant_Name]),
    ContractorsBefore = Distinct(Before[Contractor_Name]),
    ContractorsAfter = Distinct(After[Contractor_Name]),
    ProjectNamesAfter = Distinct(After[Project_Name]),
    DepartmentsBefore = Distinct(Before[Department]),
    DepartmentsAfter = Distinct(After[Department]),
    PlaceholdersBefore = Placeholders(Before[Consultant_Name]) + Placeholders(Before[Project_Name]) + Placeholders(Before[Contractor_Name]),
    PlaceholdersAfter = Placeholders(After[Consultant_Name]) + Placeholders(After[Project_Name]) + Placeholders(After[Contractor_Name]) + Placeholders(After[Department]),
    UnmappedAfter = Unmapped(After[Consultant_Name]) + Unmapped(After[Project_Name]) + Unmapped(After[Contractor_Name]),
    // row-level proof: every fact row keeps its keys, assignments, week, KPI, values and as-exported names (now in *_Source)
    PrintBefore = List.Buffer(RowPrint(Before, {"Record_Key", "Consultant_ID", "Contract_No", "Operating_Area", "Department", "KPI_Code", "Reporting_Year", "Week_No", "KPI_Value", "Target", "Achievement_Pct", "Due_Date", "Demo_Flag", "Consultant_Name", "Project_Name", "Contractor_Name"})),
    PrintAfter = List.Buffer(RowPrint(After, {"Record_Key", "Consultant_ID", "Contract_No", "Operating_Area", "Department_Code", "KPI_Code", "Reporting_Year", "Week_No", "KPI_Value", "Target", "Achievement_Pct", "Due_Date", "Demo_Flag", "Consultant_Name_Source", "Project_Name_Source", "Contractor_Name_Source"})),
    RowMismatches = List.Count(List.Select(List.Zip({PrintBefore, PrintAfter}), each _{0} <> _{1})),
    Rows = {
        {1, "Fact rows (table grain)", Text.From(RowsBefore), Text.From(RowsAfter), Flag(RowsBefore = RowsAfter), "Normalization must not add or remove rows"},
        {2, "KPI values entered (non-blank)", Text.From(List.Count(ValuesBefore)), Text.From(List.Count(ValuesAfter)), Flag(List.Count(ValuesBefore) = List.Count(ValuesAfter)), "Missing values stay missing - never converted to zero"},
        {3, "Sum of KPI_Value (checksum)", Num(SumBefore), Num(SumAfter), Flag(Same(SumBefore, SumAfter)), ""},
        {4, "Sum of Target (checksum)", Num(TargetBefore), Num(TargetAfter), Flag(Same(TargetBefore, TargetAfter)), ""},
        {5, "Sum of exported Achievement_Pct (checksum)", Num(AchievementBefore), Num(AchievementAfter), Flag(Same(AchievementBefore, AchievementAfter)), ""},
        {6, "Distinct reporting weeks", Text.From(WeeksBefore), Text.From(WeeksAfter), Flag(WeeksBefore = WeeksAfter), ""},
        {7, "Distinct Contract_No", Text.From(ContractsBefore), Text.From(ContractsAfter), Flag(ContractsBefore = ContractsAfter), "Prototype baseline: 99"},
        {8, "Distinct Consultant_ID", Text.From(ConsultantIdsBefore), Text.From(ConsultantIdsAfter), Flag(ConsultantIdsBefore = ConsultantIdsAfter), "Prototype baseline: 20"},
        {9, "Distinct Operation Areas (assignments unchanged)", Text.From(AreasBefore), Text.From(AreasAfter), Flag(AreasBefore = AreasAfter), "COA / EOA / SOA / WOA codes are not renamed"},
        {10, "Consultant names: exactly one per Consultant_ID", Text.From(ConsultantNamesBefore) & " exported names", Text.From(ConsultantNamesAfter) & " names / " & Text.From(ConsultantIdsAfter) & " IDs", Flag(ConsultantNamesAfter = ConsultantIdsAfter), ""},
        {11, "Contractor names: one-to-one mapping", Text.From(ContractorsBefore), Text.From(ContractorsAfter), Flag(ContractorsBefore = ContractorsAfter), "Prototype baseline: 12. Fewer After = two exported names mapped to one contractor"},
        {12, "Project names unique per Contract_No", Text.From(ContractsAfter) & " contracts", Text.From(ProjectNamesAfter) & " names", Flag(ProjectNamesAfter = ContractsAfter), ""},
        {13, "Department labels: one per code", Text.From(DepartmentsBefore) & " codes", Text.From(DepartmentsAfter) & " labels", Flag(DepartmentsBefore = DepartmentsAfter), ""},
        {14, "Placeholder entity names (Demo / Test / Sample / Placeholder / Dummy)", Text.From(PlaceholdersBefore), Text.From(PlaceholdersAfter), Flag(PlaceholdersAfter = 0), "Synthetic-data provenance (Demo_Flag) is not an entity name and is kept"},
        {15, "Unmapped or unbound entity names", "", Text.From(UnmappedAfter), Flag(UnmappedAfter = 0), "Details in Entity_Master_Review"},
        {16, "Every fact row identical apart from display names (order-independent row fingerprint)", Text.From(List.Count(PrintBefore)) & " rows", Text.From(RowMismatches) & " differing", Flag(RowMismatches = 0), "Fingerprint = Record_Key, IDs, area, department code, KPI, week, value, target, achievement, due date, Demo_Flag and the as-exported names (kept in *_Source columns)"}
    },
    Result = #table(type table [Check_Order = Int64.Type, Check = text, Before = text, After = text, Status = text, Note = text], Rows)
in
    Result'''

def column_block(name, dtype, hidden=False, fmt=None):
    s = f"\tcolumn {name}\n\t\tdataType: {dtype}\n"
    if hidden: s += "\t\tisHidden\n"
    if fmt: s += f"\t\tformatString: {fmt}\n"
    return s + f"\t\tlineageTag: {U()}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {name}\n\n\t\tannotation SummarizationSetBy = Automatic\n\n"

def rebuild_table(fname, table, new_cols, partition_m, comment_cols):
    t = rd(f"tables/{fname}")
    head = t[: t.index("\tcolumn ")]
    existing = {m.group(1): m.group(0) for m in re.finditer(r"\tcolumn (\S+)\n.*?(?=\n\tcolumn |\n\tpartition )", t, re.S)}
    order = re.findall(r"\n\tcolumn (\S+)\n", "\n" + t)
    body = "".join(existing[c].rstrip("\n") + "\n\n" for c in order)
    body += "".join(column_block(*c) for c in new_cols)
    tail = t[t.index("\tannotation PBI_NavigationStepName", t.index("\tpartition ")):]
    part = f"\tpartition {table} = m\n\t\tmode: import\n\t\tsource =\n{ind(partition_m, 4)}\n\n"
    wr(f"tables/{fname}", head + body + part + tail)

def main():
    e = rd("expressions.tmdl")
    if "expression FactData_Normalized" in e: sys.exit("already applied")
    # 1) remove the v2.2 optional consultant reader (replaced by Entity_Consultants_Raw)
    i = e.index("expression Consultant_Master_Raw ="); j = e.index("\nexpression ", i + 1)
    e = e[:i] + e[j + 1:]
    # 2) repoint the consultant master path to the governed master folder (lineage tag kept)
    old = 'expression FilePath_Consultant_Master = DataRoot & "\\source\\Master\\Consultant_Master.csv"'
    assert old in e, "consultant master path not found"
    e = e.replace(old, 'expression FilePath_Consultant_Master = FolderPath_EntityMaster & "\\consultants_master.csv"')
    # 3) new expressions
    add = expr_block("FolderPath_EntityMaster", 'DataRoot & "\\master"', "Text", multi=False)
    for name, f in PATHS:
        add += expr_block(name, f'FolderPath_EntityMaster & "\\{f}"', "Text", multi=False)
    for name, path, file, desc, cols, notnull, keys, distinct, int_col in READERS:
        add += expr_block(name, reader_m(desc, file, cols, path, notnull, keys, distinct, int_col), "Table")
    add += expr_block("fnNormalizeContractors", FN_CONTRACTORS, "Function")
    add += expr_block("fnNormalizeDepartments", FN_DEPARTMENTS, "Function")
    add += expr_block("FactData_Normalized", FACT_NORMALIZED, "Table")
    add += expr_block("Entity_Project_Master", PROJECT_MASTER, "Table")
    add += expr_block("Entity_Master_Review", MASTER_REVIEW, "Table")
    add += expr_block("Entity_Normalization_Check", NORMALIZATION_CHECK, "Table")
    wr("expressions.tmdl", e.rstrip("\n") + "\n\n" + add)
    # 4) dimensions
    rebuild_table("DimProject.tmdl", "DimProject", [
        ("Department_Code", "string"), ("Department_Short_Name", "string"), ("Operation_Area_Name", "string"),
        ("Contractor_ID", "string"), ("Contractor_Full_Name", "string"), ("Contractor_Short_Name", "string"),
        ("Contractor_Entity_Source_Type", "string", True), ("Contractor_Binding_Method", "string", True),
        ("Project_Short_Name", "string"), ("Site_Location", "string"), ("Project_Type", "string"), ("Voltage_Level", "string"),
        ("Project_Status", "string"), ("Project_Entity_Source_Type", "string", True), ("Project_Binding_Method", "string", True),
        ("Project_Name_Source", "string", True), ("Contractor_Name_Source", "string", True)], DIMPROJECT, None)
    rebuild_table("DimConsultant.tmdl", "DimConsultant", [
        ("Consultant_Display_Name", "string"), ("Consultant_Short_Name", "string"),
        ("Consultant_Name_Source", "string", True), ("Entity_Source_Type", "string", True)], DIMCONSULTANT, None)
    # 5) FactKPI: read the normalized exports + declare the traceability / identifier columns
    f = rd("tables/FactKPI.tmdl")
    assert f.count("Source = FactData_Raw,") == 1
    f = f.replace("Source = FactData_Raw,", "Source = FactData_Normalized,")
    cols = "".join(column_block(*c) for c in [("Department_Code", "string"), ("Contractor_ID", "string"),
                                                ("Consultant_Name_Source", "string", True), ("Project_Name_Source", "string", True),
                                                ("Contractor_Name_Source", "string", True)])
    k = f.index("\tpartition FactKPI = m")
    wr("tables/FactKPI.tmdl", f[:k] + cols + f[k:])
    # 6) query order
    m = rd("model.tmdl")
    qo = re.search(r"annotation PBI_QueryOrder = (\[.*?\])", m).group(1)
    order = [x for x in eval(qo) if x != "Consultant_Master_Raw"]
    new = ["FolderPath_EntityMaster"] + [p for p, _ in PATHS] + [r[0] for r in READERS] + \
          ["fnNormalizeContractors", "fnNormalizeDepartments", "FactData_Normalized", "Entity_Project_Master", "Entity_Master_Review", "Entity_Normalization_Check"]
    pos = order.index("FactData_Raw") + 1
    order = order[:pos] + [n for n in new if n not in order] + order[pos:]
    m = m.replace(qo, "[" + ",".join(f'"{x}"' for x in order) + "]")
    wr("model.tmdl", m)
    print("applied: expressions +", len(PATHS) + len(READERS) + 7, "queries; DimProject +17 cols; DimConsultant +4 cols; FactKPI +5 cols")

if __name__ == "__main__":
    main()
