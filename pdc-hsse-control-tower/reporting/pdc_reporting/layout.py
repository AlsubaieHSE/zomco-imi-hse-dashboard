"""Workbook layout: sheet names, table names, column order and the formula of every calculated column.

One definition serves three consumers, so they can never drift apart:
  * workbook.py writes the formulas from these patterns;
  * excelcalc.py-based mirror computes the same values (cached values);
  * readback.py checks that a returned workbook still holds exactly these formulas (formula preservation).
Patterns use {r} for the row number; every reference is a plain A1 reference or a workbook-level name.
"""
from xlsxwriter.utility import xl_col_to_name

SHEETS = ["Overview", "Portfolio", "KPI_Input", "Evidence_Register", "Validation", "Data_Export", "KPI_Reference",
          "Instructions", "_Lists", "_Control"]
HIDDEN_SHEETS = ["_Lists", "_Control"]
TABLES = {"Portfolio": "tblPortfolio", "KPI_Input": "tblKPIInput", "Evidence_Register": "tblEvidence",
          "Validation": "tblValidation", "Data_Export": "tblDataExport", "KPI_Reference": "tblKPIRef",
          "_Lists": "tblCalendar"}
FIRST_ROW = 5            # first data row (1-based) on report sheets: rows 1-3 title band, row 4 table header
EXPORT_FIRST_ROW = 2     # Data_Export: header in row 1, data from row 2 (machine-readable, no decoration)

# --------------------------------------------------------------------------------------------- columns
# kind: key (locked reference), ref (locked reference), input (editable), calc (formula, locked), audit (locked, grouped)
PORTFOLIO = [
    ("Contract_No", "key", 15), ("Project_Name", "ref", 44), ("Project_Short_Name", "ref", 28),
    ("Operation_Area_Code", "ref", 11), ("Operation_Area", "ref", 22), ("Department_Code", "ref", 12),
    ("Department", "ref", 24), ("Contractor_ID", "ref", 11), ("Contractor", "ref", 30), ("Site_Location", "ref", 18),
    ("Project_Type", "ref", 22), ("Voltage_Level", "ref", 10), ("Project_Status", "ref", 14),
    ("Reporting_Week", "calc", 14), ("KPI_Rows", "calc", 9), ("Required_Inputs", "calc", 10),
    ("Completed_Inputs", "calc", 11), ("Input_Completion", "calc", 11), ("Values_Entered", "calc", 10),
    ("Evidence_Required", "calc", 10), ("Evidence_Referenced", "calc", 11), ("Evidence_Status", "calc", 24),
    ("Validation_Issues", "calc", 10), ("Validation_Status", "calc", 18), ("Consultant_ID", "ref", 11),
    ("Project_Verification_Status", "ref", 40), ("Export_Project_Name", "audit", 30), ("Export_Contractor_Name", "audit", 30),
]
KPI_INPUT = [
    ("Row_ID", "key", 22), ("Contract_No", "key", 14), ("Project", "calc", 26), ("KPI_Code", "key", 10),
    ("KPI_Name", "ref", 40), ("Actual_Value", "input", 13), ("Target_Value", "ref", 11), ("Unit_Proposed", "ref", 12),
    ("Direction", "ref", 16), ("Achievement_Pct", "calc", 12), ("RAG_Status", "calc", 11), ("Input_Status", "calc", 28),
    ("Input_Route", "ref", 20), ("Applicability", "ref", 22), ("Evidence_Required", "ref", 10),
    ("Evidence_Reference", "input", 16), ("Evidence_Status", "calc", 22), ("Deficiency", "input", 28),
    ("Corrective_Action", "input", 28), ("Action_Owner", "input", 18), ("Due_Date", "input", 12),
    ("Closure_Status", "input", 16), ("Remarks", "input", 28), ("Row_Validation", "calc", 30), ("KPI_Domain", "ref", 18),
    ("KPI_Definition", "ref", 50), ("Source_ID", "ref", 9), ("Reporting_Week", "calc", 13),
    # audit block (grouped, collapsed): the source record exactly as loaded, and helper calculations
    ("Loaded_From_Source", "audit", 9), ("Loaded_KPI_Value", "audit", 12), ("Loaded_Target", "audit", 12),
    ("Loaded_Achievement_Pct", "audit", 12), ("Loaded_Status_Key", "audit", 9), ("Loaded_RAG_Status", "audit", 11),
    ("Loaded_Record_Key", "audit", 30), ("Loaded_Source_File", "audit", 30), ("Loaded_Week_Label", "audit", 12),
    ("Performance_Profile", "audit", 14), ("Demo_Flag", "audit", 9), ("Value_Changed", "calc", 9),
    ("Achievement_Ratio", "calc", 11), ("Status_Key", "calc", 8), ("Dup_Count", "calc", 7), ("KPI_Known", "calc", 8),
    ("Contract_Known", "calc", 8),
]
EVIDENCE = [
    ("Evidence_ID", "input", 16), ("Contract_No", "input", 15), ("KPI_Code", "input", 10), ("Reporting_Week", "calc", 13),
    ("Evidence_Type", "input", 22), ("Evidence_Reference", "input", 34), ("Evidence_Date", "input", 12),
    ("Evidence_Status", "input", 18), ("Verification_Status", "calc", 30), ("Record_Type", "calc", 24),
    ("Remarks", "input", 30), ("Entry_Check", "calc", 30), ("Synthetic_Flag", "audit", 9),
]
VALIDATION = [("Check_ID", "key", 8), ("Check", "ref", 46), ("Scope", "ref", 18), ("Result_Count", "calc", 12),
              ("Status", "calc", 10), ("What_To_Do", "ref", 70)]
KPI_REF = [
    ("KPI_Code", "key", 10), ("Source_ID", "ref", 9), ("KPI_Name", "ref", 40), ("KPI_Domain", "ref", 18),
    ("Description", "ref", 50), ("Indicator_Nature", "ref", 14), ("Calculation_Method", "ref", 36),
    ("Unit_Proposed_Review", "ref", 14), ("Performance_Direction", "ref", 18), ("Approved_Direction", "ref", 18),
    ("Target", "ref", 10), ("RAG_Thresholds", "ref", 24), ("Is_Rated", "ref", 8), ("Frequency", "ref", 11),
    ("Source_Owner", "ref", 22), ("Source_System", "ref", 22), ("Evidence_Requirement", "ref", 30),
    ("Input_Route", "ref", 20), ("Route_Source", "ref", 36), ("Approval_Reference", "ref", 18),
    ("Readiness_Status", "ref", 16), ("Mapping_Status", "ref", 16),
]
CALENDAR = [("Week_Key", 10), ("Week_Label", 12), ("Week_Start", 12), ("Week_End", 12), ("Submission_Deadline", 18),
            ("Input_Open_DateTime", 18), ("Reporting_Year", 8), ("Week_No", 8)]

ROUTE_LABELS_BLANK_STATE = [  # Input_Route label -> Input_Status when the value is blank (order matters for the formula)
    ("Consultant-entered", "Missing - required"),
    ("Central source", "Central source"),
    ("External system", "External system"),
    ("Calculated", "Calculated"),
    ("Not applicable", "Not applicable"),
]


def letters(cols):
    return {name: xl_col_to_name(i) for i, (name, *_rest) in enumerate(cols)}


P = letters(PORTFOLIO)
K = letters(KPI_INPUT)
E = letters(EVIDENCE)
V = letters(VALIDATION)
R = letters(KPI_REF)


class Layout:
    """Concrete layout of one workbook (row counts fix every range)."""

    def __init__(self, n_projects, n_rows, n_evidence, n_kpis, n_weeks, export_columns):
        self.n_projects = max(n_projects, 1)
        self.n_rows = max(n_rows, 1)
        self.n_evidence = max(n_evidence, 1)
        self.n_kpis = max(n_kpis, 1)
        self.n_weeks = max(n_weeks, 1)
        self.export_columns = list(export_columns)
        self.X = {name: xl_col_to_name(i) for i, name in enumerate(self.export_columns)}

    # last data row numbers (1-based)
    @property
    def p_last(self):
        return FIRST_ROW + self.n_projects - 1

    @property
    def k_last(self):
        return FIRST_ROW + self.n_rows - 1

    @property
    def e_last(self):
        return FIRST_ROW + self.n_evidence - 1

    @property
    def r_last(self):
        return FIRST_ROW + self.n_kpis - 1

    @property
    def x_last(self):
        return EXPORT_FIRST_ROW + self.n_rows - 1

    @property
    def cal_last(self):
        return 1 + self.n_weeks

    def rng(self, sheet, col, first, last):
        return f"{sheet}!${col}${first}:${col}${last}"

    def kr(self, name):
        return self.rng("KPI_Input", K[name], FIRST_ROW, self.k_last)

    def pr(self, name):
        return self.rng("Portfolio", P[name], FIRST_ROW, self.p_last)

    def er(self, name):
        return self.rng("Evidence_Register", E[name], FIRST_ROW, self.e_last)

    def xr(self, name):
        return self.rng("Data_Export", self.X[name], EXPORT_FIRST_ROW, self.x_last)

    # ----------------------------------------------------------------------------------------- KPI_Input
    def kpi_input_formulas(self, method):
        c = K
        same = lambda a, b: f'IF(AND({a}="",{b}=""),TRUE,IF(OR({a}="",{b}=""),FALSE,{a}={b}))'  # noqa: E731
        carry = f'AND(${c["Loaded_From_Source"]}{{r}}="Y",${c["Value_Changed"]}{{r}}=FALSE)'
        blank_state = '"Not entered (route pending)"'
        for label, state in reversed(ROUTE_LABELS_BLANK_STATE):
            blank_state = f'IF(${c["Input_Route"]}{{r}}="{label}","{state}",{blank_state})'
        if method.status_basis == "pct":
            status_calc = (f'IF(${c["Achievement_Pct"]}{{r}}="","",IF(${c["Achievement_Pct"]}{{r}}>=100,1,'
                           f'IF(${c["Achievement_Pct"]}{{r}}>=90,2,3)))')
        else:
            status_calc = (f'IF(${c["Achievement_Ratio"]}{{r}}="","",IF(${c["Achievement_Ratio"]}{{r}}>=1,1,'
                           f'IF(${c["Achievement_Ratio"]}{{r}}>=0.9,2,3)))')
        blank_rag = method.blank_rag.replace('"', '""')
        v, t, d = f'${c["Actual_Value"]}{{r}}', f'${c["Target_Value"]}{{r}}', f'${c["Direction"]}{{r}}'
        evid = self.rng("Evidence_Register", E["Evidence_ID"], FIRST_ROW, self.e_last)
        pieces = [
            f'IF(${c["Input_Status"]}{{r}}="Missing - required","Missing value; ","")',
            f'IF(${c["Input_Status"]}{{r}}="Invalid value","Not a number; ","")',
            f'IF(AND(${c["Due_Date"]}{{r}}<>"",NOT(ISNUMBER(${c["Due_Date"]}{{r}}))),"Due date not a date; ","")',
            f'IF(${c["Evidence_Status"]}{{r}}="Required - missing","Evidence missing; ","")',
            f'IF(${c["Evidence_Status"]}{{r}}="Reference not in register","Unknown evidence ID; ","")',
            f'IF(${c["Dup_Count"]}{{r}}>1,"Duplicate row; ","")',
            f'IF(${c["KPI_Known"]}{{r}}=FALSE,"Unknown KPI; ","")',
            f'IF(${c["Contract_Known"]}{{r}}=FALSE,"Unknown contract; ","")',
            f'IF(AND(LEFT(${c["Applicability"]}{{r}},14)="Not applicable",${c["Input_Status"]}{{r}}="Entered"),"Value on non-applicable KPI; ","")',
        ]
        msgs = "&".join(pieces)
        return {
            "Project": f'IFERROR(T(INDEX({self.pr("Project_Short_Name")},MATCH(${c["Contract_No"]}{{r}},{self.pr("Contract_No")},0))),"Unknown contract")',
            "Achievement_Pct": f'IF({carry},IF(${c["Loaded_Achievement_Pct"]}{{r}}="","",${c["Loaded_Achievement_Pct"]}{{r}}),'
                               f'IF(${c["Achievement_Ratio"]}{{r}}="","",ROUND(${c["Achievement_Ratio"]}{{r}}*100,2)))',
            "RAG_Status": f'IF({carry},IF(${c["Loaded_RAG_Status"]}{{r}}="","",${c["Loaded_RAG_Status"]}{{r}}),'
                          f'IF(${c["Status_Key"]}{{r}}="","{blank_rag}",CHOOSE(${c["Status_Key"]}{{r}},"On Target","At Risk","Critical")))',
            "Input_Status": f'IF({v}="",{blank_state},IF(ISNUMBER({v}),"Entered","Invalid value"))',
            "Evidence_Status": f'IF(${c["Evidence_Reference"]}{{r}}<>"",IF(SUMPRODUCT(--({evid}=${c["Evidence_Reference"]}{{r}}))>0,'
                               f'"Referenced","Reference not in register"),IF(${c["Evidence_Required"]}{{r}}="Y","Required - missing",'
                               f'IF(${c["Evidence_Required"]}{{r}}="N","Not required","Requirement pending")))',
            "Row_Validation": f'IF(({msgs})="","OK",LEFT({msgs},LEN({msgs})-2))',
            "Reporting_Week": 'Week_Label',
            "Value_Changed": f'IF(${c["Loaded_From_Source"]}{{r}}="Y",NOT(AND({same(v, "$" + c["Loaded_KPI_Value"] + "{r}")},'
                             f'{same(t, "$" + c["Loaded_Target"] + "{r}")})),TRUE)',
            "Achievement_Ratio": f'IF(OR(NOT(ISNUMBER({v})),NOT(ISNUMBER({t}))),"",IF({t}=0,IF({v}=0,1,0),'
                                 f'IF(ISNUMBER(SEARCH("lower is better",{d})),IF({v}<={t},1,{t}/{v}),{v}/{t})))',
            "Status_Key": f'IF({carry},IF(${c["Loaded_Status_Key"]}{{r}}="","",${c["Loaded_Status_Key"]}{{r}}),{status_calc})',
            "Dup_Count": f'SUMPRODUCT(--({self.kr("Row_ID")}=${c["Row_ID"]}{{r}}))',
            "KPI_Known": f'SUMPRODUCT(--(KPI_Codes=${c["KPI_Code"]}{{r}}))>0',
            "Contract_Known": f'SUMPRODUCT(--(Portfolio_Contracts=${c["Contract_No"]}{{r}}))>0',
        }

    # ----------------------------------------------------------------------------------------- Portfolio
    def portfolio_formulas(self):
        c, kc = P, self.kr
        a = f'${c["Contract_No"]}{{r}}'
        return {
            "Reporting_Week": "Week_Label",
            "KPI_Rows": f'COUNTIF({kc("Contract_No")},{a})',
            "Required_Inputs": f'COUNTIFS({kc("Contract_No")},{a},{kc("Input_Route")},"Consultant-entered")',
            "Completed_Inputs": f'COUNTIFS({kc("Contract_No")},{a},{kc("Input_Route")},"Consultant-entered",{kc("Input_Status")},"Entered")',
            "Input_Completion": f'IF(${c["Required_Inputs"]}{{r}}=0,"",${c["Completed_Inputs"]}{{r}}/${c["Required_Inputs"]}{{r}})',
            "Values_Entered": f'COUNTIFS({kc("Contract_No")},{a},{kc("Input_Status")},"Entered")',
            "Evidence_Required": f'COUNTIFS({kc("Contract_No")},{a},{kc("Evidence_Required")},"Y")',
            "Evidence_Referenced": f'COUNTIFS({kc("Contract_No")},{a},{kc("Evidence_Required")},"Y",{kc("Evidence_Status")},"Referenced")',
            "Evidence_Status": f'IF(${c["Evidence_Required"]}{{r}}=0,IF(COUNTIFS({kc("Contract_No")},{a},{kc("Evidence_Required")},"Pending")>0,'
                               f'"Requirement pending","No evidence required"),IF(${c["Evidence_Referenced"]}{{r}}>=${c["Evidence_Required"]}{{r}},'
                               f'"Complete",${c["Evidence_Referenced"]}{{r}}&" of "&${c["Evidence_Required"]}{{r}}&" referenced"))',
            "Validation_Issues": f'COUNTIFS({kc("Contract_No")},{a},{kc("Row_Validation")},"<>OK")',
            "Validation_Status": f'IF(${c["Validation_Issues"]}{{r}}>0,"Draft / Incomplete",IF(${c["Required_Inputs"]}{{r}}=0,"Routing pending","Ready"))',
        }

    # ----------------------------------------------------------------------------------------- Evidence register
    def evidence_formulas(self, synthetic_rows=()):
        c = E
        a = f'${c["Evidence_ID"]}{{r}}'
        ids = self.er("Evidence_ID")
        pieces = [
            f'IF(SUMPRODUCT(--({ids}={a}))>1,"Duplicate ID; ","")',
            f'IF(SUMPRODUCT(--(Portfolio_Contracts=${c["Contract_No"]}{{r}}))=0,"Unknown contract; ","")',
            f'IF(SUMPRODUCT(--(KPI_Codes=${c["KPI_Code"]}{{r}}))=0,"Unknown KPI; ","")',
            f'IF(${c["Evidence_Reference"]}{{r}}="","Reference missing; ","")',
            f'IF(AND(${c["Evidence_Date"]}{{r}}<>"",NOT(ISNUMBER(${c["Evidence_Date"]}{{r}}))),"Date not a date; ","")',
        ]
        msgs = "&".join(pieces)
        return {
            "Reporting_Week": f'IF({a}="","",Week_Label)',
            "Verification_Status": f'IF({a}="","","Not verified - pending P&TS review")',
            "Record_Type": f'IF({a}="","",IF(${c["Synthetic_Flag"]}{{r}}="Y","SYNTHETIC - illustrative only","Consultant entry"))',
            "Entry_Check": f'IF({a}="","",IF(({msgs})="","OK",LEFT({msgs},LEN({msgs})-2)))',
        }

    # ----------------------------------------------------------------------------------------- Data_Export
    def export_formulas(self, method, fallback_template):
        k = lambda name: f'KPI_Input!${K[name]}{{k}}'  # noqa: E731  ({k} = KPI_Input row of this export row)
        tpl = method.record_key_template or fallback_template
        from .excelcalc import excel_key_formula
        refs = {"{C}": "Consultant_ID", "{P}": k("Contract_No"), "{K}": k("KPI_Code"), "{Y}": "Reporting_Year",
                "{W}": "Week_No", "{W2}": 'TEXT(Week_No,"00")'}
        look = lambda col: f'T(INDEX({self.pr(col)},MATCH({k("Contract_No")},{self.pr("Contract_No")},0)))'  # noqa: E731
        txt = lambda name: f'IF({k(name)}="","",{k(name)})'  # noqa: E731
        due = k("Due_Date")
        f = {
            "Record_Key": f'IF({k("Loaded_Record_Key")}<>"",{k("Loaded_Record_Key")},{excel_key_formula(tpl, refs)})',
            "Consultant_ID": "Consultant_ID",
            "Consultant_Name": "Export_Consultant_Name",
            "Contract_No": k("Contract_No"),
            "Project_Name": f'IFERROR({look("Export_Project_Name")},"")',
            "Contractor_Name": f'IFERROR({look("Export_Contractor_Name")},"")',
            "Operating_Area": f'IFERROR({look("Operation_Area_Code")},"")',
            "Department": f'IFERROR({look("Department_Code")},"")',
            "Performance_Profile": txt("Performance_Profile"),
            "KPI_Code": k("KPI_Code"),
            "Source_ID": txt("Source_ID"),
            "KPI_Name": txt("KPI_Name"),
            "Reporting_Year": "Reporting_Year",
            "Week_No": "Week_No",
            "Week_Label": f'IF({k("Loaded_Week_Label")}<>"",{k("Loaded_Week_Label")},Week_Label)',
            "KPI_Value": f'IF(ISNUMBER({k("Actual_Value")}),{k("Actual_Value")},"")',
            "Target": f'IF(ISNUMBER({k("Target_Value")}),{k("Target_Value")},"")',
            "Achievement_Pct": k("Achievement_Pct"),
            "Status_Key": k("Status_Key"),
            "RAG_Status": k("RAG_Status"),
            "Deficiency": txt("Deficiency"),
            "Corrective_Action": txt("Corrective_Action"),
            "Action_Owner": txt("Action_Owner"),
            "Due_Date": f'IF({due}="","",IF(ISNUMBER({due}),YEAR({due})&"-"&TEXT(MONTH({due}),"00")&"-"&TEXT(DAY({due}),"00"),{due}))',
            "Closure_Status": txt("Closure_Status"),
            "Source_File": "Workbook_File",
            "Demo_Flag": f'IF({k("Demo_Flag")}<>"",{k("Demo_Flag")},T(Data_Provenance_Flag))',
            "Contractor_ID": f'IFERROR({look("Contractor_ID")},"")',
        }
        return {c: f[c] for c in self.export_columns}
