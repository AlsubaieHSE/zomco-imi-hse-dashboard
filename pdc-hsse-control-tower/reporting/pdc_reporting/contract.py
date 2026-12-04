"""Source and ingestion contracts.

The contract is DERIVED from the V2.4.1 Power Query code (expressions.tmdl), the same way
tools/build_source_health.py does, so the generator demands exactly what a Power BI refresh demands.
A frozen copy (contract.json) ships with the generator so it runs without the PBIP; the release
gate re-derives the contract from the PBIP and fails if the two differ.

Run `python -m pdc_reporting.contract <pbip definition folder>` to regenerate contract.json.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACT_FILE = os.path.join(HERE, "contract.json")

_M_TYPES = {"type text": "text", "type number": "number", "type date": "date",
            "Int64.Type": "int", "type datetime": "datetime", "type any": "any"}


def _block(expr_text, name):
    i = expr_text.index(f"expression {name} =")
    j = expr_text.find("\nexpression ", i + 1)
    return expr_text[i: j if j > 0 else None]


def _typed(seg):
    return [(c, _M_TYPES[t]) for c, t in re.findall(
        r'\{"([^"]+)",\s*(type text|type number|type date|Int64\.Type|type datetime|type any)\}', seg)]


def _path_literal(expr_text, name):
    m = re.search(rf'expression {name} = (?:DataRoot|FolderPath_EntityMaster) & "([^"]+)"', expr_text)
    return m.group(1).lstrip("\\") if m else None


def derive_from_pbip(definition_dir):
    """Parse the Power Query source contract from <SemanticModel>/definition/expressions.tmdl."""
    e = open(os.path.join(definition_dir, "expressions.tmdl"), encoding="utf-8").read().replace("\r\n", "\n")
    out = {}

    fact = _block(e, "FactData_Raw")
    seg = fact[fact.index("ChangeTypes"):]
    file_name = re.search(r'\[Name\] = "([^"]+)"', fact).group(1)
    out["data_export"] = {
        "query": "FactData_Raw",
        "file_name": file_name,
        "folder": "source\\Consultants",
        "folder_rule": "every file whose name is exactly '%s' (case-sensitive, not hidden) at any depth below the folder" % file_name,
        "encoding": "utf-8 (65001)", "delimiter": ",", "quote_style": "QuoteStyle.Csv",
        "type_culture": "none given - the refresh machine's culture is used: write ISO dates (yyyy-mm-dd) and '.' decimals",
        "columns": [{"name": c, "type": t} for c, t in _typed(seg)],
        "additive_columns": [{"name": "Contractor_ID", "type": "text",
                              "consumer": "V2.4.1 fnNormalizeContractors precedence 1 (Contractor_ID carried by the export is preserved)"}],
        "not_added": [{"name": "Submission_Status",
                       "reason": "FactKPI would start deriving Submission_Status_Key from it; the governed submission path is Submission_Register.csv"}],
        "grain": ["Consultant_ID", "Contract_No", "KPI_Code", "Reporting_Year", "Week_No"],
        "unique_key": "Record_Key",
        "deduplication_in_model": "none - FactData_Raw appends every Data_Export.csv it finds (Table.Combine)",
    }

    reg = _block(e, "Submission_Register_Raw")
    cols = re.findall(r'"([^"]+)"', re.search(r"RegisterColumns = \{([^}]*)\}", reg).group(1))
    typed = dict(_typed(reg[reg.index("Typed ="):]))
    out["submission_register"] = {
        "query": "Submission_Register_Raw -> Fact_ConsultantSubmission",
        "file_name": re.search(r'\[Name\] = "([^"]+)"', reg).group(1),
        "folder": "source\\Consultants",
        "folder_rule": "every file with this exact name at any depth below the folder (optional source)",
        "type_culture": "en-US",
        "columns": [{"name": c, "type": typed.get(c, "text")} for c in cols],
        "grain": ["Consultant_ID", "Contract_No", "Reporting_Year", "Week_No"],
        "received_values": {"Y": ["Y", "YES", "TRUE", "1", "RECEIVED"], "N": ["N", "NO", "FALSE", "0", "NOT RECEIVED", "MISSING"],
                            "other": "null (unknown) - never counted as received or missing"},
        "ready_value": "Ready",
        "selection": "Table.SelectColumns(..., MissingField.UseNull): extra columns are ignored, missing columns become null",
    }

    for key, q in (("kpi_master", "KPI_Master_Raw"), ("calendar", "Calendar_Raw"), ("governance", "KPI_Governance_Raw")):
        b = _block(e, q)
        sheet = re.search(r'Item="([^"]+)",Kind="Sheet"', b).group(1)
        skip = int(re.search(r"Table\.Skip\(Sheet, (\d+)\)", b).group(1))
        path_expr = re.search(r"File\.Contents\((\w+)\)", b).group(1)
        tseg = b[b.index("TransformColumnTypes"):]
        tseg = tseg[: tseg.index("})") + 2]
        removed = re.search(r'Table\.RemoveColumns\(#"Changed Type",\{([^}]*)\}', b)
        out[key] = {
            "query": q, "file": _path_literal(e, path_expr), "sheet": sheet, "skip_rows": skip,
            "header_rule": f"row {skip + 1} of the sheet's used range holds the column names (Table.Skip {skip} + PromoteHeaders)",
            "columns": [{"name": c, "type": t} for c, t in _typed(tseg)],
            "ignored_columns": re.findall(r'"([^"]+)"', removed.group(1)) if removed else [],
        }

    ent = {}
    for q, fn_expr in (("Entity_Consultants_Raw", "FilePath_Consultant_Master"), ("Entity_Contractors_Raw", "FilePath_Contractor_Master"),
                       ("Entity_ContractorSourceMap_Raw", "FilePath_Contractor_Source_Map"), ("Entity_Departments_Raw", "FilePath_Department_Master"),
                       ("Entity_OperationAreas_Raw", "FilePath_Operation_Area_Master"), ("Entity_ProjectCatalogue_Raw", "FilePath_Project_Catalogue"),
                       ("Entity_Projects_Raw", "FilePath_Project_Master")):
        b = _block(e, q)
        ent[q] = {"file": "master\\" + _path_literal(e, fn_expr),
                  "columns": re.findall(r'"([^"]+)"', re.search(r"Cols = \{([^}]*)\}", b).group(1))}
    out["entity_master"] = ent
    # pDataRoot: only the fact that it is a Power Query parameter is recorded - its default value is a machine path
    # (allowed in the PBIP only), so it is never copied into the generator's files
    out["parameters"] = {
        "pDataRoot_is_parameter": bool(re.search(r'expression pDataRoot = "[^"]*" meta \[IsParameterQuery=true', e)),
        "Default_Reporting_Week_Key": int(re.search(r"expression Default_Reporting_Week_Key = (\d+)", e).group(1)),
    }
    return out


def load():
    with open(CONTRACT_FILE, encoding="utf-8") as f:
        return json.load(f)


def export_columns(contract=None):
    c = contract or load()
    return [x["name"] for x in c["data_export"]["columns"]]


def export_types(contract=None):
    c = contract or load()
    return {x["name"]: x["type"] for x in c["data_export"]["columns"]}


def register_columns(contract=None):
    c = contract or load()
    return [x["name"] for x in c["submission_register"]["columns"]]


def compare(embedded, derived):
    """Return a list of differences between two contract dictionaries (empty = identical)."""
    diffs = []

    def walk(a, b, path):
        if type(a) is not type(b):
            diffs.append(f"{path}: type {type(a).__name__} != {type(b).__name__}")
        elif isinstance(a, dict):
            for k in sorted(set(a) | set(b)):
                if k not in a or k not in b:
                    diffs.append(f"{path}.{k}: present only in {'derived' if k not in a else 'embedded'}")
                else:
                    walk(a[k], b[k], f"{path}.{k}")
        elif isinstance(a, list):
            if len(a) != len(b):
                diffs.append(f"{path}: length {len(a)} != {len(b)}")
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{path}[{i}]")
        elif a != b:
            diffs.append(f"{path}: {a!r} != {b!r}")

    walk(embedded, derived, "contract")
    return diffs


if __name__ == "__main__":
    d = derive_from_pbip(sys.argv[1])
    with open(CONTRACT_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("contract.json written:", len(d["data_export"]["columns"]), "export columns,",
          len(d["submission_register"]["columns"]), "register columns")
