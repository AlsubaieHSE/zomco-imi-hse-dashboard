"""CPI v2.2 measure specification -> TMDL block inserted into Measure.tmdl.
Every measure states numerator / denominator in its description. Week-pinned
measures use the SAME pattern as the governed v2.1 measures
(REMOVEFILTERS(DimWeek) + TREATAS({[Selected Week Key]}, DimWeek[Week_Key]))."""
import sys, re

WK = "REMOVEFILTERS(DimWeek),\n    TREATAS({[Selected Week Key]}, DimWeek[Week_Key])"
PWK = "REMOVEFILTERS(DimWeek),\n    TREATAS({[Prior Week Key]}, DimWeek[Week_Key])"
PCT = "0.0%;-0.0%;0.0%"
PP = "+0.0;-0.0;0.0"
INT = "#,0"
SINT = "+#,0;-#,0;0"
REG = "COUNTROWS(ALL(Fact_ConsultantSubmission)) > 0"

M = []  # (folder, name, fmt, description, expression)
def m(folder, name, fmt, desc, expr): M.append((folder, name, fmt, desc, expr.strip("\n")))

F_A = "Consultant Intelligence\\A Profile"
F_B = "Consultant Intelligence\\B Portfolio Performance"
F_E = "Consultant Intelligence\\E Weekly Intelligence"
F_F = "Consultant Intelligence\\F Reporting Assurance"
F_G = "Consultant Intelligence\\G Governance & Data Quality"

# ---------------- A. Profile ----------------
m(F_A, "Consultant Display Name", None,
  "Individual consultant (person) in scope. Display label only; DimConsultant[Consultant_ID] is the key.", """
VAR _name = SELECTEDVALUE(DimConsultant[Consultant_Name])
RETURN
SWITCH(
    TRUE(),
    NOT ISBLANK(_name), _name,
    ISFILTERED(DimConsultant[Consultant_Name]) || ISFILTERED(DimConsultant[Consultant_ID]), "Multiple consultants selected",
    "All consultants - select one"
)""")
m(F_A, "Consultant Company Display", None,
  "Employer of the selected consultant. Supplementary only; sourced from the optional Consultant_Master (never inferred).", """
IF(
    HASONEVALUE(DimConsultant[Consultant_ID]),
    COALESCE(SELECTEDVALUE(DimConsultant[Consultant_Company]), "Not provided in source"),
    "-"
)""")
m(F_A, "Consultant ID Display", None, "Stable technical key of the selected consultant.", """
IF(HASONEVALUE(DimConsultant[Consultant_ID]), SELECTEDVALUE(DimConsultant[Consultant_ID]), "-")""")
m(F_A, "Consultant Identity Provenance", None,
  "Where the identity comes from (Entity Master vs unverified Data_Export) and its verification state.", """
IF(
    HASONEVALUE(DimConsultant[Consultant_ID]),
    SELECTEDVALUE(DimConsultant[Identity_Provenance]) & " | " & SELECTEDVALUE(DimConsultant[Identity_Verification_Status]),
    "-"
)""")
m(F_A, "Week KPI Rows", INT,
  "Exported KPI assessment rows (FactKPI) in the selected reporting week for the current filter context.", f"""
CALCULATE(
    COUNTROWS(FactKPI),
    {WK}
)""")
m(F_A, "Assigned Projects", INT,
  "Distinct Contract_No with at least one exported KPI row in the selected week (assignment as recorded in Data_Export; not contract-verified).", f"""
CALCULATE(
    DISTINCTCOUNT(FactKPI[Contract_No]),
    {WK}
)""")
m(F_A, "Projects Reporting", INT,
  "Distinct Contract_No with at least one KPI_Value entered in the selected week. Project contract status (active/closed) is not in source.", f"""
VAR _n =
    CALCULATE(
        DISTINCTCOUNT(FactKPI[Contract_No]),
        {WK},
        NOT ISBLANK(FactKPI[KPI_Value])
    )
RETURN
IF([Week KPI Rows] > 0, COALESCE(_n, 0))""")
m(F_A, "Operation Areas Covered", None,
  "Operation Areas of the projects exported for the selected week.", f"""
CALCULATE(
    CONCATENATEX(VALUES(FactKPI[Operating_Area]), FactKPI[Operating_Area], ", ", FactKPI[Operating_Area], ASC),
    {WK}
)""")
m(F_A, "Departments Covered", INT,
  "Distinct departments of the projects exported for the selected week.", f"""
CALCULATE(
    DISTINCTCOUNT(FactKPI[Department]),
    {WK}
)""")
m(F_A, "Reporting Week Display", None, "Reporting week driving every week-pinned measure on the page.", """
COALESCE([Selected Week Label], "Week key " & [Selected Week Key])""")
m(F_A, "Portfolio Reporting Status", None,
  "Export-based reporting state for the selected week: projects reporting vs assigned, and missing KPI values.", """
VAR _rows = [Week KPI Rows]
VAR _assigned = [Assigned Projects]
VAR _reporting = [Projects Reporting]
VAR _missing = [Missing KPI Values]
RETURN
SWITCH(
    TRUE(),
    COALESCE(_rows, 0) = 0, "No export rows for week",
    _reporting = 0, "No KPI values entered",
    _reporting = _assigned && _missing = 0, "All projects reporting, complete",
    _reporting = _assigned, "All reporting; " & FORMAT(_missing, "#,0") & " values missing",
    FORMAT(_reporting, "0") & " of " & FORMAT(_assigned, "0") & " projects reporting"
)""")

# ---------------- B. Portfolio performance ----------------
m(F_B, "Portfolio Achievement (Project-Weighted)", PCT,
  "PROVISIONAL aggregation. Mean of project-level average Achievement_Pct, selected week: each project counts once regardless of how many KPIs it rates. Not-rated KPIs (blank Achievement_Pct) excluded. Compare with KPI-weighted [Current Week Achievement].", f"""
CALCULATE(
    AVERAGEX(
        VALUES(FactKPI[Contract_No]),
        CALCULATE(AVERAGE(FactKPI[Achievement_Pct]))
    ),
    {WK}
)""")
for base, nm, fmt, d in [
    ("Rated Assessments", "Week Rated Assessments", INT, "Rated assessments (Status 1-3) in the selected week. Denominator of every rate below."),
    ("On Target Assessments", "Week On Target Assessments", INT, "Status 1 (On Target) assessments, selected week."),
    ("At Risk Assessments", "Week At Risk Assessments", INT, "Status 2 (At Risk) assessments, selected week."),
    ("Critical Assessments", "Week Critical Assessments", INT, "Status 3 (Critical) assessments, selected week."),
    ("KPI Exception Count", "Week KPI Exception Count", INT, "At Risk + Critical assessments, selected week."),
    ("Not Rated Assessments", "Week Not Rated Assessments", INT, "Status 0 (governance Not Rated) assessments, selected week - excluded from rates."),
    ("On Target Rate", "Week On Target Rate", PCT, "On Target assessments / Rated assessments, pinned to the selected week (reuses [On Target Rate])."),
    ("At Risk Rate", "Week At Risk Rate", PCT, "At Risk assessments / Rated assessments, pinned to the selected week (reuses [At Risk Rate])."),
    ("Critical Rate", "Week Critical Rate", PCT, "Critical assessments / Rated assessments, pinned to the selected week (reuses [Critical Rate])."),
    ("KPI Exception Rate", "Week KPI Exception Rate", PCT, "(At Risk + Critical) / Rated assessments, pinned to the selected week (reuses [KPI Exception Rate])."),
]:
    m(F_B, nm, fmt, d, f"""
CALCULATE(
    [{base}],
    {WK}
)""")
m(F_B, "Rated Coverage %", PCT,
  "Week Rated Assessments / Week KPI Rows. Shows how much of the exported portfolio could be rated at all (missing values and Not Rated KPIs reduce it).", """
DIVIDE([Week Rated Assessments], [Week KPI Rows])""")
m(F_B, "Achievement Change (pp)", PP,
  "Existing [Achievement Change] (KPI-weighted, raw) expressed in percentage points. Includes composition effects from KPIs entering/leaving the rated set.", """
[Achievement Change] * 100""")
m(F_B, "Attention Status", None,
  "Per project: applies the EXISTING [Projects Requiring Attention] rule (DEMO thresholds: Critical Rate >= 60% AND achievement < 85%; not approved policy).", """
VAR _rows = [Week KPI Rows]
VAR _rated = [Week Rated Assessments]
VAR _flag = [Projects Requiring Attention]
RETURN
SWITCH(
    TRUE(),
    COALESCE(_rows, 0) = 0, BLANK(),
    COALESCE(_rated, 0) = 0, "Not assessable",
    HASONEVALUE(DimProject[Contract_No]), IF(_flag > 0, "Requires attention", "Within thresholds"),
    FORMAT(COALESCE(_flag, 0), "0") & " require attention"
)""")
m(F_B, "Attention Status Color", None, "Formatting helper for [Attention Status]. Red only for the governed attention flag; grey for not assessable.", """
VAR _s = [Attention Status]
RETURN
SWITCH(TRUE(), ISBLANK(_s), BLANK(), _s = "Requires attention", "#D92D20", _s = "Not assessable", "#98A2B3", "#344054")""")

# ---------------- E. Weekly intelligence ----------------
LFL_CORE = f"""
VAR _cur = [Selected Week Key]
VAR _pri = [Prior Week Key]
VAR _curPairs =
    CALCULATETABLE(
        SUMMARIZE(FactKPI, FactKPI[Contract_No], FactKPI[KPI_Code]),
        REMOVEFILTERS(DimWeek),
        TREATAS({{_cur}}, DimWeek[Week_Key]),
        NOT ISBLANK(FactKPI[Achievement_Pct])
    )
VAR _priPairs =
    CALCULATETABLE(
        SUMMARIZE(FactKPI, FactKPI[Contract_No], FactKPI[KPI_Code]),
        REMOVEFILTERS(DimWeek),
        TREATAS({{_pri}}, DimWeek[Week_Key]),
        NOT ISBLANK(FactKPI[Achievement_Pct])
    )
VAR _common = INTERSECT(_curPairs, _priPairs)"""
m(F_E, "Like-for-Like Achievement Change (pp)", PP,
  "Selected-week minus prior-week average Achievement_Pct, computed ONLY on project x KPI pairs rated in BOTH weeks, in percentage points. Removes changes caused purely by newly available or missing data.", LFL_CORE + """
VAR _curAvg =
    CALCULATE(AVERAGE(FactKPI[Achievement_Pct]), REMOVEFILTERS(DimWeek), TREATAS({_cur}, DimWeek[Week_Key]), _common)
VAR _priAvg =
    CALCULATE(AVERAGE(FactKPI[Achievement_Pct]), REMOVEFILTERS(DimWeek), TREATAS({_pri}, DimWeek[Week_Key]), _common)
RETURN
IF(
    NOT ISBLANK(_pri) && COUNTROWS(_common) > 0,
    (_curAvg - _priAvg) * 100
)""")
m(F_E, "Like-for-Like Coverage %", PCT,
  "Comparable project x KPI pairs (rated in both weeks) / pairs rated in the selected week. Low coverage = weekly change is not representative.", LFL_CORE + """
RETURN
IF(NOT ISBLANK(_pri) && COUNTROWS(_curPairs) > 0, DIVIDE(COUNTROWS(_common), COUNTROWS(_curPairs)))""")
m(F_E, "Performance Trend", None,
  "Direction of [Like-for-Like Achievement Change (pp)] rounded to the displayed 0.1 pp precision. No threshold policy is implied.", """
VAR _d = [Like-for-Like Achievement Change (pp)]
VAR _r = ROUND(_d, 1)
RETURN
SWITCH(
    TRUE(),
    COALESCE([Week KPI Rows], 0) = 0, BLANK(),
    ISBLANK(_d), "No comparable prior week",
    _r > 0, "Improving",
    _r < 0, "Deteriorating",
    "Stable"
)""")
m(F_E, "Performance Trend Color", None, "Formatting helper for trend labels (semantic colours).", """
SWITCH([Performance Trend], "Improving", "#12B76A", "Deteriorating", "#D92D20", "Stable", "#344054", "#98A2B3")""")
for nm, op, d in [("Projects Improving", ">", "Projects whose like-for-like change is > 0.0 pp (rounded), selected vs prior week."),
                  ("Projects Deteriorating", "<", "Projects whose like-for-like change is < 0.0 pp (rounded), selected vs prior week.")]:
    m(F_E, nm, INT, d, f"""
VAR _projects =
    CALCULATETABLE(
        VALUES(FactKPI[Contract_No]),
        {WK}
    )
VAR _n =
    COUNTROWS(
        FILTER(_projects, ROUND([Like-for-Like Achievement Change (pp)], 1) {op} 0)
    )
RETURN
IF(COALESCE([Week KPI Rows], 0) > 0 && NOT ISBLANK([Prior Week Key]), COALESCE(_n, 0))""")
m(F_E, "Critical Assessments (Prior Week)", INT, "Status 3 assessments in the week before the selected week.", f"""
CALCULATE(
    [Critical Assessments],
    {PWK}
)""")
m(F_E, "Critical Movement", SINT,
  "Week Critical Assessments minus prior-week Critical Assessments (raw counts; read with [Like-for-Like Coverage %]). Blank when either week has no rows.", f"""
VAR _priRows =
    CALCULATE(
        COUNTROWS(FactKPI),
        {PWK}
    )
RETURN
IF(
    COALESCE([Week KPI Rows], 0) > 0 && COALESCE(_priRows, 0) > 0,
    COALESCE([Week Critical Assessments], 0) - COALESCE([Critical Assessments (Prior Week)], 0)
)""")
m(F_E, "Recurring Critical KPIs", INT,
  "Project x KPI pairs rated Critical in BOTH the selected and the prior week (recurring exceptions).", f"""
VAR _cur =
    CALCULATETABLE(
        SUMMARIZE(FactKPI, FactKPI[Contract_No], FactKPI[KPI_Code]),
        {WK},
        FactKPI[Status_Key] = 3
    )
VAR _pri =
    CALCULATETABLE(
        SUMMARIZE(FactKPI, FactKPI[Contract_No], FactKPI[KPI_Code]),
        {PWK},
        FactKPI[Status_Key] = 3
    )
RETURN
IF(
    COALESCE([Week KPI Rows], 0) > 0 && NOT ISBLANK([Prior Week Key]),
    COALESCE(COUNTROWS(INTERSECT(_cur, _pri)), 0)
)""")
m(F_E, "Weekly Critical Rate Trend", PCT,
  "Critical Rate per week for the ReportingWeek axis (same axis pattern as [Weekly Achievement Trend]); weeks after the selected week are blank.", """
VAR SelKey = [Selected Week Key]
VAR AxisKey = SELECTEDVALUE(ReportingWeek[Week_Key])
RETURN
IF(
    NOT ISBLANK(AxisKey) && AxisKey <= SelKey,
    CALCULATE([Critical Rate], REMOVEFILTERS(DimWeek), TREATAS({AxisKey}, DimWeek[Week_Key]))
)""")

# ---------------- F. Reporting assurance ----------------
m(F_F, "KPI Values Entered", INT, "Exported KPI rows with a KPI_Value, selected week.", f"""
VAR _n =
    CALCULATE(
        COUNTROWS(FactKPI),
        {WK},
        NOT ISBLANK(FactKPI[KPI_Value])
    )
RETURN
IF(COALESCE([Week KPI Rows], 0) > 0, COALESCE(_n, 0))""")
m(F_F, "Missing KPI Values", INT,
  "Exported KPI rows WITHOUT a KPI_Value, selected week. Missing = unreported, NOT poor performance; never scored as zero.", f"""
VAR _n =
    CALCULATE(
        COUNTROWS(FactKPI),
        {WK},
        ISBLANK(FactKPI[KPI_Value])
    )
RETURN
IF(COALESCE([Week KPI Rows], 0) > 0, COALESCE(_n, 0))""")
m(F_F, "KPI Value Completion %", PCT,
  "KPI Values Entered / Week KPI Rows (all exported rows). Denominator is EXPORTED rows, not the governed set of required consultant-route inputs - see [Input Completion %] for that.", """
DIVIDE([KPI Values Entered], [Week KPI Rows])""")
m(F_F, "Submission Register Connected", None,
  "TRUE when the governed Submission_Register source has at least one row (any week).", REG)
def reg(nm, fmt, d, body):
    m(F_F, nm, fmt, d, body)
reg("Expected Submissions", INT, "Register rows (Consultant x Project) expected for the selected week.", f"""
IF(
    {REG},
    COALESCE(CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}), 0)
)""")
reg("Received Submissions", INT, "Expected submissions flagged Workbook_Received = Y, selected week.", f"""
IF(
    {REG},
    COALESCE(CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}, Fact_ConsultantSubmission[Is_Received] = 1), 0)
)""")
reg("Missing Submissions", INT, "Expected submissions explicitly flagged as not received (Is_Received = 0). Unknown flags are not counted as missing.", f"""
IF(
    {REG},
    COALESCE(CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}, Fact_ConsultantSubmission[Is_Received] = 0), 0)
)""")
reg("Submission Coverage %", PCT, "Received Submissions / Expected Submissions (register).", """
DIVIDE([Received Submissions], [Expected Submissions])""")
reg("Required Inputs", INT, "Sum of Required_Inputs (governed consultant-route inputs) in the register, selected week.", f"""
IF({REG}, CALCULATE(SUM(Fact_ConsultantSubmission[Required_Inputs]), {WK}))""")
reg("Completed Inputs", INT, "Sum of Completed_Inputs in the register, selected week.", f"""
IF({REG}, CALCULATE(SUM(Fact_ConsultantSubmission[Completed_Inputs]), {WK}))""")
reg("Input Completion %", PCT, "Completed Inputs / Required Inputs (register). Distinct denominator from Submission Coverage and Evidence Completeness.", """
DIVIDE([Completed Inputs], [Required Inputs])""")
reg("Evidence Required", INT, "Sum of Evidence_Required in the register, selected week.", f"""
IF({REG}, CALCULATE(SUM(Fact_ConsultantSubmission[Evidence_Required]), {WK}))""")
reg("Evidence Referenced", INT, "Sum of Evidence_Referenced in the register, selected week. A filled KPI cell is NOT evidence.", f"""
IF({REG}, CALCULATE(SUM(Fact_ConsultantSubmission[Evidence_Referenced]), {WK}))""")
reg("Evidence Completeness %", PCT, "Evidence Referenced / Evidence Required (register).", """
DIVIDE([Evidence Referenced], [Evidence Required])""")
reg("Locally Ready Projects", INT, "Distinct projects whose register Local_Validation_Status = Ready, selected week.", f"""
IF(
    {REG},
    COALESCE(CALCULATE(DISTINCTCOUNT(Fact_ConsultantSubmission[Contract_No]), {WK}, Fact_ConsultantSubmission[Local_Validation_Status] = "Ready"), 0)
)""")
reg("Late Submissions", INT,
    "Register submissions with Submitted_DateTime after DimWeek[Submission_Deadline]. Blank unless a deadline exists AND timestamps are captured.", f"""
VAR _deadline =
    CALCULATE(MAX(DimWeek[Submission_Deadline]), {WK})
VAR _stamped =
    CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}, NOT ISBLANK(Fact_ConsultantSubmission[Submitted_DateTime]))
RETURN
IF(
    {REG} && NOT ISBLANK(_deadline) && COALESCE(_stamped, 0) > 0,
    COALESCE(CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}, Fact_ConsultantSubmission[Submitted_DateTime] > _deadline), 0)
)""")
NC = '"Source Not Connected"'
def disp(nm, d, ok_expr, empty_check):
    m(F_F, nm, None, d, f"""
SWITCH(
    TRUE(),
    COALESCE([Week KPI Rows], 0) = 0 && NOT ({REG}), BLANK(),
    NOT ({REG}), {NC},
    {empty_check}, "No register rows for week",
    {ok_expr}
)""")
disp("Submission Coverage Display", "Card label: Submission Coverage % with counts, or an explicit data-state label.",
     'FORMAT([Submission Coverage %], "0.0%") & " (" & FORMAT([Received Submissions], "0") & "/" & FORMAT([Expected Submissions], "0") & ")"',
     "COALESCE([Expected Submissions], 0) = 0")
disp("Input Completion Display", "Card label: Input Completion % with counts, or an explicit data-state label.",
     'IF(ISBLANK([Required Inputs]), "Required inputs not stated", FORMAT([Input Completion %], "0.0%") & " (" & FORMAT([Completed Inputs], "#,0") & "/" & FORMAT([Required Inputs], "#,0") & ")")',
     "COALESCE([Expected Submissions], 0) = 0")
disp("Evidence Completeness Display", "Card label: Evidence Completeness % with counts, or an explicit data-state label.",
     'IF(COALESCE([Evidence Required], 0) = 0, "Evidence requirement not stated", FORMAT([Evidence Completeness %], "0.0%") & " (" & FORMAT([Evidence Referenced], "#,0") & "/" & FORMAT([Evidence Required], "#,0") & ")")',
     "COALESCE([Expected Submissions], 0) = 0")
disp("Locally Ready Display", "Card label: locally validated (Ready) projects vs expected, or a data-state label.",
     'FORMAT([Locally Ready Projects], "0") & " of " & FORMAT(CALCULATE(DISTINCTCOUNT(Fact_ConsultantSubmission[Contract_No]), REMOVEFILTERS(DimWeek), TREATAS({[Selected Week Key]}, DimWeek[Week_Key])), "0") & " projects"',
     "COALESCE([Expected Submissions], 0) = 0")
m(F_F, "Late Submissions Display", None,
  "Late submissions only where a governed cut-off AND submission timestamps exist; otherwise an explicit data-state label. Timestamps are never manufactured.", f"""
VAR _deadline =
    CALCULATE(MAX(DimWeek[Submission_Deadline]), {WK})
VAR _stamped =
    CALCULATE(COUNTROWS(Fact_ConsultantSubmission), {WK}, NOT ISBLANK(Fact_ConsultantSubmission[Submitted_DateTime]))
RETURN
SWITCH(
    TRUE(),
    COALESCE([Week KPI Rows], 0) = 0 && NOT ({REG}), BLANK(),
    ISBLANK(_deadline), "Not Defined - Submission Cut-off Pending",
    NOT ({REG}), {NC},
    COALESCE(_stamped, 0) = 0, "Not measurable - no submission timestamps",
    FORMAT([Late Submissions], "0") & " late"
)""")

# ---------------- G. Governance & data quality ----------------
m(F_G, "Data Provenance Status", None,
  "States whether the in-scope source rows are flagged DEMO via FactKPI[Demo_Flag]. Shown on the page so synthetic data is never read as actual performance.", """
VAR _vals = CALCULATETABLE(VALUES(FactKPI[Demo_Flag]), REMOVEFILTERS(DimWeek))
VAR _flagged =
    FILTER(
        _vals,
        NOT ISBLANK(FactKPI[Demo_Flag])
            && NOT (UPPER(TRIM(FactKPI[Demo_Flag])) IN {"N", "NO", "FALSE", "0"})
    )
RETURN
SWITCH(
    TRUE(),
    COUNTROWS(_vals) = 0, BLANK(),
    COUNTROWS(_flagged) > 0,
        "DEMO / SYNTHETIC SOURCE (Demo_Flag = " & CONCATENATEX(_flagged, FactKPI[Demo_Flag], ", ") & ") - illustrative, not verified performance",
    "Demo_Flag not set - provenance unverified"
)""")
m(F_G, "Management Focus", None,
  "Rule-based prompts that point management at the evidence on the page. They restate measured facts; they are NOT an approved escalation policy or a rating.", """
VAR _att = [Projects Requiring Attention]
VAR _rec = [Recurring Critical KPIs]
VAR _det = [Projects Deteriorating]
VAR _miss = [Missing KPI Values]
VAR _parts =
    {
        IF(_att > 0, "Review " & FORMAT(_att, "0") & " project(s) breaching the provisional attention rule"),
        IF(_rec > 0, "Investigate " & FORMAT(_rec, "#,0") & " KPI(s) Critical in consecutive weeks"),
        IF(_det > 0, FORMAT(_det, "0") & " project(s) deteriorating like-for-like"),
        IF(_miss > 0, "Request " & FORMAT(_miss, "#,0") & " missing KPI value(s) before validation"),
        IF(NOT (COUNTROWS(ALL(Fact_ConsultantSubmission)) > 0), "Evidence & submission assurance cannot be confirmed (register not connected)")
    }
VAR _txt = CONCATENATEX(FILTER(_parts, NOT ISBLANK([Value])), [Value], "  |  ")
RETURN
IF(COALESCE([Week KPI Rows], 0) = 0, BLANK(), IF(_txt = "", "No exception prompts for this selection", _txt))""")
for nm, expr, d in [
    ("DimConsultant Duplicate Keys", "COUNTROWS(DimConsultant) - DISTINCTCOUNT(DimConsultant[Consultant_ID])", "QA: must be 0 (unique consultant key)."),
    ("Consultant Name Conflicts", "COALESCE(COUNTROWS(FILTER(DimConsultant, DimConsultant[Consultant_Name_Variants] > 1)), 0)", "QA: Consultant_IDs exported with more than one name spelling."),
    ("Consultants Without Master Record", "COALESCE(COUNTROWS(FILTER(DimConsultant, DimConsultant[Master_Name_Check] = \"NO_MASTER_RECORD\")), 0)", "QA: consultants whose identity is not confirmed by the entity master."),
    ("Consultant Master Name Mismatches", "COALESCE(COUNTROWS(FILTER(DimConsultant, DimConsultant[Master_Name_Check] = \"MISMATCH\")), 0)", "QA: export name differs from master name."),
    ("Project Attribute Conflicts", "COALESCE(COUNTROWS(FILTER(DimProject, DimProject[Attribute_Variant_Count] > 1)), 0)", "QA: contracts exported with more than one name / area / department / contractor."),
    ("Projects With Multiple Consultants", "COALESCE(COUNTROWS(FILTER(DimProject, DimProject[Consultant_Assignment_Count] > 1)), 0)", "QA: contracts assigned to more than one consultant across the loaded weeks."),
    ("FactKPI Rows Without Consultant Key", "COALESCE(CALCULATE(COUNTROWS(FactKPI), ISBLANK(FactKPI[Consultant_ID]), REMOVEFILTERS()), 0)", "QA: fact rows that cannot be attributed to a consultant."),
    ("Distinct Consultant IDs", "COUNTROWS(DimConsultant)", "QA: expected 20 for the prototype baseline."),
    ("Distinct Projects", "COUNTROWS(DimProject)", "QA: expected 99 for the prototype baseline."),
    ("Distinct Contractors", "DISTINCTCOUNT(DimProject[Contractor_Name])", "QA: expected 12 for the prototype baseline (names only; no Contractor_ID in source)."),
    ("Submission Register Duplicate Rows", "VAR _n = COUNTROWS(ALL(Fact_ConsultantSubmission)) RETURN IF(_n > 0, _n - COUNTROWS(SUMMARIZE(ALL(Fact_ConsultantSubmission), Fact_ConsultantSubmission[Consultant_ID], Fact_ConsultantSubmission[Contract_No], Fact_ConsultantSubmission[Week_Key])))", "QA: register rows breaking the Consultant x Project x Week grain. Blank = register not connected."),
]:
    m(F_G, nm, INT, d, expr)

def tmdl(gen_guid):
    out = []
    for folder, name, fmt, desc, expr in M:
        body = "\n".join(("\t\t\t" + l) if l.strip() else "" for l in expr.split("\n"))
        out.append(f"\t/// {desc}\n\tmeasure '{name}' =\n\t\t\t\n{body}\n")
        if fmt: out.append(f"\t\tformatString: {fmt}\n")
        out.append(f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {gen_guid()}\n\n")
    return "".join(out)

if __name__ == "__main__":
    import uuid
    path = sys.argv[1]
    s = open(path, newline="").read()
    marker = "\tcolumn Placeholder"
    # Idempotent: run against the v2.1 Measure.tmdl (git baseline); refuses a second insert.
    if "measure 'Week KPI Rows'" in s:
        sys.exit("CPI measures already present - restore Measure.tmdl from baseline first")
    block = tmdl(lambda: str(uuid.uuid4())).replace("\r\n", "\n").replace("\n", "\r\n")
    i = s.index(marker)
    s = s[:i] + block + s[i:]
    open(path, "w", newline="").write(s)
    print(f"inserted {len(M)} measures")
