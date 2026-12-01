"""Executive Experience measure layer (additive). Inserted into Measure.tmdl; never edits existing measures.
Every week-pinned measure uses the governed pattern REMOVEFILTERS(DimWeek)+TREATAS({[Selected Week Key]})."""
import sys, uuid

WK = "REMOVEFILTERS(DimWeek), TREATAS({[Selected Week Key]}, DimWeek[Week_Key])"
PWK = "REMOVEFILTERS(DimWeek), TREATAS({[Prior Week Key]}, DimWeek[Week_Key])"
PCT, INT, PP = "0.0%;-0.0%;0.0%", "#,0", "+0.0;-0.0;0.0"
CRIT, RATED, OKR = "FactKPI[Status_Key] = 3", "FactKPI[Status_Key] IN {1, 2, 3}", "FactKPI[Status_Key] IN {1, 2}"
def PAIRS(key, cond):
    return (f"CALCULATETABLE(SUMMARIZE(FactKPI, FactKPI[Contract_No], FactKPI[KPI_Code]), "
            f"REMOVEFILTERS(DimWeek), TREATAS({{{key}}}, DimWeek[Week_Key]), {cond})")
M = []
def m(folder, name, fmt, desc, expr): M.append((f"Executive Experience\\{folder}", name, fmt, desc, expr.strip("\n")))
GUARD = "COALESCE([Week KPI Rows], 0) > 0"

# ---------------- recurrence & trend intelligence
m("Recurrence", "Prior 2 Week Key", "0", "Week key two weeks before the selected week (calendar order).", """
VAR _p = [Prior Week Key]
RETURN IF(NOT ISBLANK(_p), MAXX(FILTER(ALL(DimWeek[Week_Key]), DimWeek[Week_Key] < _p), DimWeek[Week_Key]))""")
m("Recurrence", "Newly Critical KPIs", INT,
  "Project x KPI pairs Critical in the selected week that were RATED On Target / At Risk in the prior week.", f"""
VAR _cur = [Selected Week Key]
VAR _pri = [Prior Week Key]
VAR _c = {PAIRS("_cur", CRIT)}
VAR _ok = {PAIRS("_pri", OKR)}
RETURN IF({GUARD} && NOT ISBLANK(_pri), COALESCE(COUNTROWS(INTERSECT(_c, _ok)), 0))""")
m("Recurrence", "Critical Without Prior Rating", INT,
  "Critical pairs this week with no rated status in the prior week (new data, not a proven deterioration).", f"""
VAR _cur = [Selected Week Key]
VAR _pri = [Prior Week Key]
VAR _c = {PAIRS("_cur", CRIT)}
VAR _r = {PAIRS("_pri", RATED)}
RETURN IF({GUARD} && NOT ISBLANK(_pri), COALESCE(COUNTROWS(EXCEPT(_c, _r)), 0))""")
m("Recurrence", "Persistently Critical KPIs (3+ Weeks)", INT,
  "Pairs Critical in the selected week AND each of the two prior weeks.", f"""
VAR _cur = [Selected Week Key]
VAR _p1 = [Prior Week Key]
VAR _p2 = [Prior 2 Week Key]
VAR _c = {PAIRS("_cur", CRIT)}
VAR _a = {PAIRS("_p1", CRIT)}
VAR _b = {PAIRS("_p2", CRIT)}
RETURN IF({GUARD} && NOT ISBLANK(_p2), COALESCE(COUNTROWS(INTERSECT(INTERSECT(_c, _a), _b)), 0))""")
m("Recurrence", "Resolved Critical KPIs", INT,
  "Pairs Critical in the prior week that are now RATED On Target / At Risk (missing data is not counted as resolved).", f"""
VAR _cur = [Selected Week Key]
VAR _pri = [Prior Week Key]
VAR _was = {PAIRS("_pri", CRIT)}
VAR _now = {PAIRS("_cur", OKR)}
RETURN IF({GUARD} && NOT ISBLANK(_pri), COALESCE(COUNTROWS(INTERSECT(_was, _now)), 0))""")
for nm, op, d in [("Status Deteriorated Assessments", ">", "Pairs rated in both weeks whose status worsened (e.g. On Target -> At Risk/Critical)."),
                  ("Status Improved Assessments", "<", "Pairs rated in both weeks whose status improved.")]:
    m("Recurrence", nm, INT, d, f"""
VAR _cur = [Selected Week Key]
VAR _pri = [Prior Week Key]
VAR _common = INTERSECT({PAIRS("_cur", RATED)}, {PAIRS("_pri", RATED)})
VAR _t =
    ADDCOLUMNS(
        _common,
        "@c", CALCULATE(MAX(FactKPI[Status_Key]), REMOVEFILTERS(DimWeek), TREATAS({{_cur}}, DimWeek[Week_Key])),
        "@p", CALCULATE(MAX(FactKPI[Status_Key]), REMOVEFILTERS(DimWeek), TREATAS({{_pri}}, DimWeek[Week_Key]))
    )
RETURN IF({GUARD} && NOT ISBLANK(_pri), COALESCE(COUNTROWS(FILTER(_t, [@c] {op} [@p])), 0))""")
m("Recurrence", "Exception Recurrence Class", None,
  "Per project x KPI row: classifies a Critical assessment as Persistent (3+ wks), Recurring (2 wks), Newly critical, or Critical with no prior rating.", f"""
VAR _s = CALCULATE(MAX(FactKPI[Status_Key]), {WK})
VAR _p1 = CALCULATE(MAX(FactKPI[Status_Key]), {PWK})
VAR _p2 = CALCULATE(MAX(FactKPI[Status_Key]), REMOVEFILTERS(DimWeek), TREATAS({{[Prior 2 Week Key]}}, DimWeek[Week_Key]))
RETURN
IF(
    HASONEVALUE(FactKPI[KPI_Code]) && HASONEVALUE(FactKPI[Contract_No]) && _s = 3,
    SWITCH(TRUE(), _p1 = 3 && _p2 = 3, "Persistent (3+ wks)", _p1 = 3, "Recurring (2 wks)", _p1 IN {{1, 2}}, "Newly critical", "Critical (no prior rating)")
)""")
m("Recurrence", "Exception Recurrence Color", None, "Formatting helper for [Exception Recurrence Class].", """
SWITCH([Exception Recurrence Class], "Persistent (3+ wks)", "#912018", "Recurring (2 wks)", "#D92D20", "Newly critical", "#B54708", "#667085")""")
m("Recurrence", "Critical Streak (Weeks)", INT,
  "Per project x KPI row: consecutive weeks up to the selected week with Critical status. A week without a rated status ends the streak.", f"""
VAR _sel = [Selected Week Key]
VAR _isCrit = CALCULATE(MAX(FactKPI[Status_Key]), {WK}) = 3
VAR _weeks =
    ADDCOLUMNS(
        FILTER(ALL(DimWeek[Week_Key]), DimWeek[Week_Key] <= _sel),
        "@s", VAR k = DimWeek[Week_Key] RETURN CALCULATE(MAX(FactKPI[Status_Key]), REMOVEFILTERS(DimWeek), TREATAS({{k}}, DimWeek[Week_Key]))
    )
VAR _break = MAXX(FILTER(_weeks, [@s] <> 3), DimWeek[Week_Key])
RETURN
IF(
    _isCrit && HASONEVALUE(FactKPI[KPI_Code]) && HASONEVALUE(FactKPI[Contract_No]),
    COUNTROWS(FILTER(_weeks, DimWeek[Week_Key] > _break))
)""")

# ---------------- normalised portfolio / regional
m("Portfolio", "Week Unassessed Assessments", INT,
  "Exported rows with no status in the selected week (KPI value or target missing). Neutral data state, not performance.", f"""
VAR _n = CALCULATE(COUNTROWS(FactKPI), {WK}, ISBLANK(FactKPI[Status_Key]))
RETURN IF({GUARD}, COALESCE(_n, 0))""")
m("Portfolio", "Not Rated Share", PCT, "Week Not Rated Assessments / Week KPI Rows.", "DIVIDE([Week Not Rated Assessments], [Week KPI Rows])")
m("Portfolio", "Unassessed Share", PCT, "Week Unassessed Assessments / Week KPI Rows.", "DIVIDE([Week Unassessed Assessments], [Week KPI Rows])")
m("Portfolio", "Reporting Coverage %", PCT, "Projects Reporting / Assigned Projects (selected week).", "DIVIDE([Projects Reporting], [Assigned Projects])")
m("Portfolio", "Attention Share of Projects", PCT,
  "Projects Requiring Attention / Assigned Projects - normalises for unequal project counts between areas. Rule is the existing PROVISIONAL threshold.",
  "DIVIDE([Projects Requiring Attention], [Assigned Projects])")
m("Portfolio", "Share of Critical Exposure", PCT,
  "This row's Critical assessments / all Critical assessments in the current slicer selection (selected week).",
  "DIVIDE([Week Critical Assessments], CALCULATE([Week Critical Assessments], ALLSELECTED()))")
m("Portfolio", "Portfolio Status Headline", None, "One-line executive signal assembled from governed measures (no new thresholds).", """
VAR _a = [Current Week Achievement]
VAR _d = [Like-for-Like Achievement Change (pp)]
VAR _cr = [Week Critical Rate]
VAR _att = [Projects Requiring Attention]
VAR _n = [Assigned Projects]
RETURN
IF(
    COALESCE([Week KPI Rows], 0) = 0, "No KPI rows for the selected week",
    [Reporting Week Display] & ":  achievement " & FORMAT(_a, "0.0%")
        & IF(ISBLANK(_d), "  (no comparable prior week)", "  (" & FORMAT(_d, "+0.0;-0.0;0.0") & " pp like-for-like)")
        & "  |  critical rate " & FORMAT(_cr, "0.0%")
        & "  |  " & FORMAT(COALESCE(_att, 0), "0") & " of " & FORMAT(_n, "0") & " projects require attention (provisional rule)"
)""")
for nm, expr, d in [
    ("Ctx Achievement", 'IF(COALESCE([Week KPI Rows], 0) > 0, "Prior week " & COALESCE(FORMAT([Previous Week Achievement], "0.0%"), "n/a") & "  |  KPI-weighted")', "Context line under the achievement card."),
    ("Ctx Change", 'IF(COALESCE([Week KPI Rows], 0) > 0, "Raw " & COALESCE(FORMAT([Achievement Change (pp)], "+0.0;-0.0;0.0"), "n/a") & " pp  |  coverage " & COALESCE(FORMAT([Like-for-Like Coverage %], "0%"), "n/a"))', "Context line under the like-for-like change card."),
    ("Ctx YTD", 'IF(COALESCE([Week KPI Rows], 0) > 0, "Weeks 1-" & [Selected Week No] & " of " & [Selected Reporting Year] & "  |  KPI-weighted")', "Context line under the YTD card."),
    ("Ctx On Target", 'IF(COALESCE([Week KPI Rows], 0) > 0, FORMAT([Week On Target Assessments], "#,0") & " of " & FORMAT([Week Rated Assessments], "#,0") & " rated assessments")', "Context line under the on-target card."),
    ("Ctx Critical", 'IF(COALESCE([Week KPI Rows], 0) > 0, FORMAT([Week Critical Assessments], "#,0") & " critical  |  " & COALESCE(FORMAT([Critical Movement], "+#,0;-#,0;0"), "n/a") & " vs prior week")', "Context line under the critical-rate card."),
    ("Ctx Attention", 'IF(COALESCE([Week KPI Rows], 0) > 0, "of " & FORMAT([Assigned Projects], "0") & " projects  |  provisional rule")', "Context line under the attention card."),
    ("Ctx Exceptions", 'IF(COALESCE([Week KPI Rows], 0) > 0, FORMAT([Week KPI Exception Count], "#,0") & " at risk + critical")', "Context line under the exception-rate card."),
    ("Ctx Coverage", 'IF(COALESCE([Week KPI Rows], 0) > 0, FORMAT([Week Rated Assessments], "#,0") & " rated of " & FORMAT([Week KPI Rows], "#,0") & " exported rows")', "Context line under the rated-coverage card."),
]:
    m("Card Context", nm, None, d, expr)

# ---------------- project profile
def prof(nm, col, d):
    m("Project Profile", nm, None, d, f"""
IF(HASONEVALUE(DimProject[Contract_No]), COALESCE(SELECTEDVALUE({col}), "Not in source"), "-")""")
m("Project Profile", "Project Display", None, "Selected project name, or guidance when several projects are in scope.", """
IF(
    HASONEVALUE(DimProject[Contract_No]),
    SELECTEDVALUE(DimProject[Project_Name]),
    "All projects in scope (" & FORMAT(COALESCE([Assigned Projects], 0), "0") & ") - select or drill through to one"
)""")
prof("Project Contract Display", "DimProject[Contract_No]", "Contract number of the selected project.")
prof("Project Contractor Display", "DimProject[Contractor_Name]", "Contractor (corporate entity) of the selected project - not the consultant.")
prof("Project Area Display", "DimProject[Operating_Area]", "Operation Area of the selected project.")
prof("Project Department Display", "DimProject[Department]", "Department of the selected project.")
m("Project Profile", "Project Consultant Display", None, "Consultant(s) (individual persons) exporting this project's KPIs in the selected week.", f"""
IF(
    HASONEVALUE(DimProject[Contract_No]),
    COALESCE(
        CALCULATE(CONCATENATEX(VALUES(FactKPI[Consultant_Name]), FactKPI[Consultant_Name], ", "), {WK}),
        "Not reported this week"
    ),
    "-"
)""")

# ---------------- KPI governance & readiness (DimKPI) - performance / data / governance kept separate
GOV = 'DimKPI[Is_Rated] = "Y" && NOT ISBLANK(DimKPI[Performance_Direction_Approved]) && DimKPI[Performance_Direction_Approved] <> "" && NOT ISBLANK(DimKPI[Target_Default])'
for nm, expr, d in [
    ("KPIs in Catalogue", "COUNTROWS(DimKPI)", "Operational KPIs in the KPI Master (DimKPI). The 34-KPI Mandatory framework is NOT in the model."),
    ("KPIs Governed for Rating", f"COALESCE(COUNTROWS(FILTER(DimKPI, {GOV})), 0)", "KPIs with Is_Rated = Y, an approved performance direction and a default target."),
    ("KPIs Not Rated (Governance)", 'COALESCE(COUNTROWS(FILTER(DimKPI, DimKPI[Is_Rated] = "N")), 0)', "KPIs explicitly excluded from RAG rating in the governance change log."),
    ("KPIs Not in Governance Log", "COALESCE(COUNTROWS(FILTER(DimKPI, ISBLANK(DimKPI[Is_Rated]))), 0)", "KPIs with no row in the governance change log."),
    ("KPIs Without Approved Direction", 'COALESCE(COUNTROWS(FILTER(DimKPI, ISBLANK(DimKPI[Performance_Direction_Approved]) || DimKPI[Performance_Direction_Approved] = "")), 0)', "KPIs whose performance direction is not approved."),
    ("KPIs Without Default Target", "COALESCE(COUNTROWS(FILTER(DimKPI, ISBLANK(DimKPI[Target_Default]))), 0)", "KPIs without a target in the KPI Master."),
    ("KPIs Without Data Owner", 'COALESCE(COUNTROWS(FILTER(DimKPI, ISBLANK(DimKPI[Data_Owner]) || DimKPI[Data_Owner] = "")), 0)', "KPIs without a named data owner."),
    ("Average Data Readiness Score", "AVERAGE(DimKPI[Data_Readiness_Score])", "Mean KPI Master Data_Readiness_Score (scale as defined in the KPI Master)."),
    ("KPIs Reported This Week", f"CALCULATE(DISTINCTCOUNT(FactKPI[KPI_Code]), {WK}, NOT ISBLANK(FactKPI[KPI_Value]))", "Distinct KPIs with at least one value entered in the selected week."),
    ("KPI Reporting Coverage %", "DIVIDE([KPIs Reported This Week], [KPIs in Catalogue])", "KPIs Reported This Week / KPIs in Catalogue."),
]:
    m("KPI Governance", nm, "0.0" if "Score" in nm else (PCT if "%" in nm else INT), d, expr)
m("KPI Governance", "KPI Governance State", None, "Per KPI: governance readiness only (not performance, not data).", """
VAR _r = SELECTEDVALUE(DimKPI[Is_Rated])
VAR _d = SELECTEDVALUE(DimKPI[Performance_Direction_Approved])
VAR _t = SELECTEDVALUE(DimKPI[Target_Default])
RETURN
IF(
    HASONEVALUE(DimKPI[KPI_Code]),
    SWITCH(TRUE(),
        ISBLANK(_r), "Not in governance log",
        _r = "N", "Not rated - governance pending",
        ISBLANK(_d) || _d = "", "Direction not approved",
        ISBLANK(_t), "Target not set",
        "Governed for rating")
)""")
m("KPI Governance", "KPI Governance State Color", None, "Navy when governed; neutral grey when pending (never red).", """
IF(HASONEVALUE(DimKPI[KPI_Code]), IF([KPI Governance State] = "Governed for rating", "#0B3A5B", "#98A2B3"))""")
m("KPI Governance", "KPI Data State (Week)", None, "Per KPI: data availability in the selected week (not performance).", f"""
VAR _rows = CALCULATE(COUNTROWS(FactKPI), {WK})
VAR _val = CALCULATE(COUNTROWS(FactKPI), {WK}, NOT ISBLANK(FactKPI[KPI_Value]))
RETURN
IF(
    HASONEVALUE(DimKPI[KPI_Code]),
    SWITCH(TRUE(),
        COALESCE(_rows, 0) = 0, "Not exported this week",
        COALESCE(_val, 0) = 0, "No values entered",
        FORMAT(DIVIDE(_val, _rows), "0%") & " entered (" & FORMAT(_val, "0") & "/" & FORMAT(_rows, "0") & ")")
)""")
m("KPI Governance", "Governed KPI Achievement", PCT,
  "Selected-week KPI-weighted achievement shown ONLY for KPIs governed for rating; blank (suppressed) otherwise, so no proxy value is presented.", """
IF(HASONEVALUE(DimKPI[KPI_Code]) && [KPI Governance State] = "Governed for rating", [Current Week Achievement])""")

def tmdl():
    out = []
    for folder, name, fmt, desc, expr in M:
        body = "\n".join(("\t\t\t" + l) if l.strip() else "" for l in expr.split("\n"))
        out.append(f"\t/// {desc}\n\tmeasure '{name}' =\n\t\t\t\n{body}\n")
        if fmt: out.append(f"\t\tformatString: {fmt}\n")
        out.append(f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {uuid.uuid4()}\n\n")
    return "".join(out)

if __name__ == "__main__":
    path = sys.argv[1]
    s = open(path, newline="").read()
    if "measure 'Prior 2 Week Key'" in s:
        sys.exit("Executive Experience measures already present")
    i = s.index("\tcolumn Placeholder")
    s = s[:i] + tmdl().replace("\r\n", "\n").replace("\n", "\r\n") + s[i:]
    open(path, "w", newline="").write(s)
    print(f"inserted {len(M)} measures")
