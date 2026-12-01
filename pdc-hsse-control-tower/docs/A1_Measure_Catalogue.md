# Appendix - CPI v2.2 Measure Catalogue

Generated from `tools/cpi_measures.py` (the single source of the measure layer). 70 measures, all in table `Measure`, display folder `Consultant Intelligence\...`. The 58 v2.1 measures are unchanged.


## A Profile

| Measure | Format | Definition (numerator / denominator, data state) |
|---|---|---|
| `Consultant Display Name` | `text` | Individual consultant (person) in scope. Display label only; DimConsultant[Consultant_ID] is the key. |
| `Consultant Company Display` | `text` | Employer of the selected consultant. Supplementary only; sourced from the optional Consultant_Master (never inferred). |
| `Consultant ID Display` | `text` | Stable technical key of the selected consultant. |
| `Consultant Identity Provenance` | `text` | Where the identity comes from (Entity Master vs unverified Data_Export) and its verification state. |
| `Week KPI Rows` | `#,0` | Exported KPI assessment rows (FactKPI) in the selected reporting week for the current filter context. |
| `Assigned Projects` | `#,0` | Distinct Contract_No with at least one exported KPI row in the selected week (assignment as recorded in Data_Export; not contract-verified). |
| `Projects Reporting` | `#,0` | Distinct Contract_No with at least one KPI_Value entered in the selected week. Project contract status (active/closed) is not in source. |
| `Operation Areas Covered` | `text` | Operation Areas of the projects exported for the selected week. |
| `Departments Covered` | `#,0` | Distinct departments of the projects exported for the selected week. |
| `Reporting Week Display` | `text` | Reporting week driving every week-pinned measure on the page. |
| `Portfolio Reporting Status` | `text` | Export-based reporting state for the selected week: projects reporting vs assigned, and missing KPI values. |

## B Portfolio Performance

| Measure | Format | Definition (numerator / denominator, data state) |
|---|---|---|
| `Portfolio Achievement (Project-Weighted)` | `0.0%;-0.0%;0.0%` | PROVISIONAL aggregation. Mean of project-level average Achievement_Pct, selected week: each project counts once regardless of how many KPIs it rates. Not-rated KPIs (blank Achievement_Pct) excluded. Compare with KPI-weighted [Current Week Achievement]. |
| `Week Rated Assessments` | `#,0` | Rated assessments (Status 1-3) in the selected week. Denominator of every rate below. |
| `Week On Target Assessments` | `#,0` | Status 1 (On Target) assessments, selected week. |
| `Week At Risk Assessments` | `#,0` | Status 2 (At Risk) assessments, selected week. |
| `Week Critical Assessments` | `#,0` | Status 3 (Critical) assessments, selected week. |
| `Week KPI Exception Count` | `#,0` | At Risk + Critical assessments, selected week. |
| `Week Not Rated Assessments` | `#,0` | Status 0 (governance Not Rated) assessments, selected week - excluded from rates. |
| `Week On Target Rate` | `0.0%;-0.0%;0.0%` | On Target assessments / Rated assessments, pinned to the selected week (reuses [On Target Rate]). |
| `Week At Risk Rate` | `0.0%;-0.0%;0.0%` | At Risk assessments / Rated assessments, pinned to the selected week (reuses [At Risk Rate]). |
| `Week Critical Rate` | `0.0%;-0.0%;0.0%` | Critical assessments / Rated assessments, pinned to the selected week (reuses [Critical Rate]). |
| `Week KPI Exception Rate` | `0.0%;-0.0%;0.0%` | (At Risk + Critical) / Rated assessments, pinned to the selected week (reuses [KPI Exception Rate]). |
| `Rated Coverage %` | `0.0%;-0.0%;0.0%` | Week Rated Assessments / Week KPI Rows. Shows how much of the exported portfolio could be rated at all (missing values and Not Rated KPIs reduce it). |
| `Achievement Change (pp)` | `+0.0;-0.0;0.0` | Existing [Achievement Change] (KPI-weighted, raw) expressed in percentage points. Includes composition effects from KPIs entering/leaving the rated set. |
| `Attention Status` | `text` | Per project: applies the EXISTING [Projects Requiring Attention] rule (DEMO thresholds: Critical Rate >= 60% AND achievement < 85%; not approved policy). |
| `Attention Status Color` | `text` | Formatting helper for [Attention Status]. Red only for the governed attention flag; grey for not assessable. |

## E Weekly Intelligence

| Measure | Format | Definition (numerator / denominator, data state) |
|---|---|---|
| `Like-for-Like Achievement Change (pp)` | `+0.0;-0.0;0.0` | Selected-week minus prior-week average Achievement_Pct, computed ONLY on project x KPI pairs rated in BOTH weeks, in percentage points. Removes changes caused purely by newly available or missing data. |
| `Like-for-Like Coverage %` | `0.0%;-0.0%;0.0%` | Comparable project x KPI pairs (rated in both weeks) / pairs rated in the selected week. Low coverage = weekly change is not representative. |
| `Performance Trend` | `text` | Direction of [Like-for-Like Achievement Change (pp)] rounded to the displayed 0.1 pp precision. No threshold policy is implied. |
| `Performance Trend Color` | `text` | Formatting helper for trend labels (semantic colours). |
| `Projects Improving` | `#,0` | Projects whose like-for-like change is > 0.0 pp (rounded), selected vs prior week. |
| `Projects Deteriorating` | `#,0` | Projects whose like-for-like change is < 0.0 pp (rounded), selected vs prior week. |
| `Critical Assessments (Prior Week)` | `#,0` | Status 3 assessments in the week before the selected week. |
| `Critical Movement` | `+#,0;-#,0;0` | Week Critical Assessments minus prior-week Critical Assessments (raw counts; read with [Like-for-Like Coverage %]). Blank when either week has no rows. |
| `Recurring Critical KPIs` | `#,0` | Project x KPI pairs rated Critical in BOTH the selected and the prior week (recurring exceptions). |
| `Weekly Critical Rate Trend` | `0.0%;-0.0%;0.0%` | Critical Rate per week for the ReportingWeek axis (same axis pattern as [Weekly Achievement Trend]); weeks after the selected week are blank. |

## F Reporting Assurance

| Measure | Format | Definition (numerator / denominator, data state) |
|---|---|---|
| `KPI Values Entered` | `#,0` | Exported KPI rows with a KPI_Value, selected week. |
| `Missing KPI Values` | `#,0` | Exported KPI rows WITHOUT a KPI_Value, selected week. Missing = unreported, NOT poor performance; never scored as zero. |
| `KPI Value Completion %` | `0.0%;-0.0%;0.0%` | KPI Values Entered / Week KPI Rows (all exported rows). Denominator is EXPORTED rows, not the governed set of required consultant-route inputs - see [Input Completion %] for that. |
| `Submission Register Connected` | `text` | TRUE when the governed Submission_Register source has at least one row (any week). |
| `Expected Submissions` | `#,0` | Register rows (Consultant x Project) expected for the selected week. |
| `Received Submissions` | `#,0` | Expected submissions flagged Workbook_Received = Y, selected week. |
| `Missing Submissions` | `#,0` | Expected submissions explicitly flagged as not received (Is_Received = 0). Unknown flags are not counted as missing. |
| `Submission Coverage %` | `0.0%;-0.0%;0.0%` | Received Submissions / Expected Submissions (register). |
| `Required Inputs` | `#,0` | Sum of Required_Inputs (governed consultant-route inputs) in the register, selected week. |
| `Completed Inputs` | `#,0` | Sum of Completed_Inputs in the register, selected week. |
| `Input Completion %` | `0.0%;-0.0%;0.0%` | Completed Inputs / Required Inputs (register). Distinct denominator from Submission Coverage and Evidence Completeness. |
| `Evidence Required` | `#,0` | Sum of Evidence_Required in the register, selected week. |
| `Evidence Referenced` | `#,0` | Sum of Evidence_Referenced in the register, selected week. A filled KPI cell is NOT evidence. |
| `Evidence Completeness %` | `0.0%;-0.0%;0.0%` | Evidence Referenced / Evidence Required (register). |
| `Locally Ready Projects` | `#,0` | Distinct projects whose register Local_Validation_Status = Ready, selected week. |
| `Late Submissions` | `#,0` | Register submissions with Submitted_DateTime after DimWeek[Submission_Deadline]. Blank unless a deadline exists AND timestamps are captured. |
| `Submission Coverage Display` | `text` | Card label: Submission Coverage % with counts, or an explicit data-state label. |
| `Input Completion Display` | `text` | Card label: Input Completion % with counts, or an explicit data-state label. |
| `Evidence Completeness Display` | `text` | Card label: Evidence Completeness % with counts, or an explicit data-state label. |
| `Locally Ready Display` | `text` | Card label: locally validated (Ready) projects vs expected, or a data-state label. |
| `Late Submissions Display` | `text` | Late submissions only where a governed cut-off AND submission timestamps exist; otherwise an explicit data-state label. Timestamps are never manufactured. |

## G Governance & Data Quality

| Measure | Format | Definition (numerator / denominator, data state) |
|---|---|---|
| `Data Provenance Status` | `text` | States whether the in-scope source rows are flagged DEMO via FactKPI[Demo_Flag]. Shown on the page so synthetic data is never read as actual performance. |
| `Management Focus` | `text` | Rule-based prompts that point management at the evidence on the page. They restate measured facts; they are NOT an approved escalation policy or a rating. |
| `DimConsultant Duplicate Keys` | `#,0` | QA: must be 0 (unique consultant key). |
| `Consultant Name Conflicts` | `#,0` | QA: Consultant_IDs exported with more than one name spelling. |
| `Consultants Without Master Record` | `#,0` | QA: consultants whose identity is not confirmed by the entity master. |
| `Consultant Master Name Mismatches` | `#,0` | QA: export name differs from master name. |
| `Project Attribute Conflicts` | `#,0` | QA: contracts exported with more than one name / area / department / contractor. |
| `Projects With Multiple Consultants` | `#,0` | QA: contracts assigned to more than one consultant across the loaded weeks. |
| `FactKPI Rows Without Consultant Key` | `#,0` | QA: fact rows that cannot be attributed to a consultant. |
| `Distinct Consultant IDs` | `#,0` | QA: expected 20 for the prototype baseline. |
| `Distinct Projects` | `#,0` | QA: expected 99 for the prototype baseline. |
| `Distinct Contractors` | `#,0` | QA: expected 12 for the prototype baseline (names only; no Contractor_ID in source). |
| `Submission Register Duplicate Rows` | `#,0` | QA: register rows breaking the Consultant x Project x Week grain. Blank = register not connected. |
