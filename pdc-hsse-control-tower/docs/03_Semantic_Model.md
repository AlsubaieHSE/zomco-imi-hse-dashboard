# 03 · Semantic Model Documentation (v2.2)

## 1. Data architecture

```
Consultant workbooks (per consultant folder)
  └─ Data_Export.csv ──────────────► FactData_Raw (M, v2.1) ─┬─► FactKPI      (fact, project × KPI × week)
                                                             ├─► DimProject   (1 row per Contract_No)        [hardened v2.2]
                                                             └─► DimConsultant(1 row per Consultant_ID)       [new v2.2]
  └─ Submission_Register.csv (optional) ► Submission_Register_Raw ► Fact_ConsultantSubmission (consultant × project × week) [new]
Master\Consultant_Master.csv (optional) ► Consultant_Master_Raw ──► enriches DimConsultant (company, verification)       [new]
KPI Master workbook  ► KPI_Master_Raw + KPI_Governance_Raw ► DimKPI ; Calendar_Raw ► DimWeek ► ReportingWeek (calc, axis)
```

**v2.3:** every source is resolved from **one parameter, `pDataRoot`**, through text-only path queries:

```
pDataRoot → DataRoot → FilePath_KPI_Master        = <root>\source\PDC_KPI_Dashboard_DEMO.xlsx
                     → FilePath_Fact_Data         = <root>\source\PDC_Procedure_16_…_DEMO.xlsx   (folder anchor only)
                     → FilePath_KPI_Governance    = <root>\documentation\KPI_Direction_Change_Log.xlsx
                     → FolderPath_Consultants     = <root>\source\Consultants
                     → FilePath_Consultant_Master = <root>\source\Master\Consultant_Master.csv
```

Source queries reference these path queries exactly as v2.1 referenced its hard-coded ones, so the query and privacy structure is unchanged. `Source_Health` reports missing files and schema gaps without failing.

**Target pattern (Fabric):** Consultant Excel → controlled ingestion (Dataflow Gen2 / notebook writing the same `Data_Export` + `Submission_Register` schemas to a Lakehouse) → data-quality validation → this semantic model (Direct Lake or import) → reporting. Because the model consumes *schemas*, not workbook layouts, that migration does not change any measure.

## 2. Relationships & filter propagation

```
DimOperationArea ─┐
DimKPI ───────────┤
DimStatus ────────┤
DimSubmissionStatus┤                         (all single-direction, 1 → *)
DimActionStatus ──┤
DimProject ───────┼──► FactKPI ◄──── DimWeek ◄─ (ReportingWeek: disconnected axis table)
DimConsultant ────┘        
DimConsultant ────┐
DimProject ───────┼──► Fact_ConsultantSubmission
DimWeek ──────────┘
AccountabilityFramework  (disconnected reference table)
```

* **Consultant → Projects → KPI Assessments → Week:** the Consultant slicer filters `DimConsultant`, which filters `FactKPI` on `Consultant_ID`. Project tables use `DimProject` columns *plus measures*; a project appears only when its measures are non-blank for that consultant (visual filter `[Week KPI Rows] ≥ 1`). No bidirectional relationship is needed or used.
* `DimConsultant` is **not** filtered by Area/Department/Contractor selections (single direction). The consultant *list* therefore stays complete, while every *measure* respects those selections. The comparison table additionally hides consultants with no rows in scope.
* **Week:** `DimWeek` slicer → `[Selected Week Key]`. Week-pinned measures replace the week filter with `TREATAS({[Selected Week Key]})`; prior-week measures use `[Prior Week Key]` (the previous key in the calendar — if that week has no data the comparison is blank, never zero).
* `Operating_Area` filtering uses the existing `DimOperationArea → FactKPI` path; Department / Contractor use `DimProject` attributes.

## 3. Grain

| Table | Grain | Key |
|---|---|---|
| FactKPI | one KPI assessment: Contract_No × KPI_Code × Week (per consultant export) | Record_Key (source) |
| Fact_ConsultantSubmission | one *expected* submission: Consultant_ID × Contract_No × Week | composite (duplicates counted by `[Submission Register Duplicate Rows]`) |
| DimProject | Contract_No | Contract_No |
| DimConsultant | individual consultant (person) | Consultant_ID |
| DimWeek | reporting week | Week_Key = Year×100 + Week_No |

Separate `Fact_KPIInputQuality` / `Fact_EvidenceStatus` tables were **not** created: they would share the identical grain and keys as `Fact_ConsultantSubmission`, so they are columns of it (no redundant tables).

## 4. Identity governance

* **Consultant = person.** `Consultant_Name` is the display label, `Consultant_ID` the key, `Consultant_Company` supplementary and sourced **only** from `Consultant_Master.csv` (or a `Consultant_Company` column if the export ever carries one).
* `Identity_Provenance` = `Entity Master` | `Data_Export (unverified)`; `Identity_Verification_Status` from the master, else `Not verified`; `Master_Name_Check` = MATCH / MISMATCH / NO_MASTER_RECORD.
* **Contractor ≠ consultant.** Contractor is a project attribute (`DimProject[Contractor_Name]`), never attributed to the consultant. The source carries no `Contractor_ID`; none is manufactured (backlog B-06).
* **Projects** carry `Project_Verification_Status = "Not verified - consultant Data_Export only"` until an authoritative contract register is connected.
* Variants (two names for one ID / contract) are **counted, not resolved** — see Model Assurance section D.

## 5. KPI aggregation logic

| Level | Definition | Status |
|---|---|---|
| KPI assessment | `Achievement_Pct` per row, governed in FactKPI M (v2.1): approved direction, `Is_Rated = N` → Not Rated (status 0); target 0 handled; lower-is-better capped at 1; **higher-is-better uncapped** | v2.1, unchanged |
| Status | ≥ 100 % On Target (1), ≥ 90 % At Risk (2), else Critical (3) | v2.1, unchanged |
| Rates | status count ÷ **rated** assessments (1-3); Not Rated and missing excluded | v2.1 measures, week-pinned wrappers in v2.2 |
| KPI-weighted achievement | mean of all rated rows (`Current Week Achievement`) | v2.1 — used for cross-page consistency |
| Project-weighted achievement | mean of project means (`Portfolio Achievement (Project-Weighted)`) | **provisional** (aggregation rule not approved) |
| Weekly change | raw (`Achievement Change (pp)`) and **like-for-like** (pairs rated in both weeks) + coverage | v2.2 |
| Attention | existing `Projects Requiring Attention` rule (DEMO thresholds) | reused, labelled provisional |

## 6. Reporting assurance integration

| Metric | Source | Numerator | Denominator | When unavailable |
|---|---|---|---|---|
| Exported KPI rows / values entered / missing / value completion | FactKPI (connected) | rows with KPI_Value | exported rows | blank if no rows |
| Submission coverage | register | Is_Received = 1 | expected rows | `Source Not Connected` |
| Missing submissions | register | Is_Received = 0 (explicit only) | — | `Source Not Connected` |
| Input completion | register | Completed_Inputs | Required_Inputs | `Required inputs not stated` |
| Evidence completeness | register | Evidence_Referenced | Evidence_Required | `Evidence requirement not stated` |
| Locally ready | register | projects with status Ready | projects expected | `Source Not Connected` |
| Late submissions | register + DimWeek | Submitted_DateTime > Submission_Deadline | — | `Not Defined - Submission Cut-off Pending` (no deadline) / `Not measurable - no submission timestamps` |

**Contracts** (header-only templates in `docs/templates/`):

* `<source folder>\Consultants\**\Submission_Register.csv` — `Consultant_ID, Contract_No, Reporting_Year, Week_No, Workbook_Received (Y/N), Required_Inputs, Completed_Inputs, Evidence_Required, Evidence_Referenced, Local_Validation_Status (Ready/Draft/Incomplete), Submitted_DateTime (ISO 8601, optional), Workbook_File`
* `<source folder>\Master\Consultant_Master.csv` — `Consultant_ID, Consultant_Name, Consultant_Company, Identity_Verification_Status`

New weeks require **no DAX change**: append rows for the new week. Nothing in the model hard-codes Week 39 except the `Default_Reporting_Week_Key` parameter.

## 7. Mandatory KPI governance

The model distinguishes operational KPI performance (FactKPI), KPI governance (`DimKPI[Is_Rated]`, `Performance_Direction_Approved`, `Readiness_Status`) and data readiness (`Data_Readiness_Score`). The 34-KPI mandatory framework baseline (11 lagging / 23 leading; 11 / 4 / 4 / 15 readiness) could **not** be verified: the KPI master workbook is not in the package (QA D03). No mandatory-KPI visual was added in v2.2, so no proxy value is presented.
