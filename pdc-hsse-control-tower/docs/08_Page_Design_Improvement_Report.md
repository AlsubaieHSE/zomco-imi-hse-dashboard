# 08 · Page-by-Page Design Improvement Report: V2.3 Executive Experience Upgrade

**Benchmark.** Consultant Performance Intelligence is the frozen benchmark and was not modified. It sets the shared design system used on every upgraded page:

- **Canvas:** 1280 px wide, FitToWidth with vertical scroll, 12 px margins.
- **Header:** 72 px header band with slicers on the right.
- **Sections:** lettered sections, each headed by its management question.
- **Grid:** 4 px gap between card rows, 8 px between panels; white panels with 12 px rounded borders.
- **Colours:** semantic colours only (green = on target, amber = at risk, red = critical, grey = missing / not rated / pending). The amber provenance banner flags DEMO data.

New elements on the upgraded pages:

- **Navigation strip:** a native page navigator at y = 76.
- **Reading order:** each page follows *Executive signal → Performance context → Risk exposure → Root cause → Required action*.
- **Wireframes:** drawn from PBIR coordinates for every page, in `docs/assets/wire_<page id>.png`. They are not Power BI renders.

---

## 1. Executive Overview → Executive Command Center (`845358614650a1624700`)

| | |
|---|---|
| **What was wrong** | Two KPI card rows overlapped, a defect repaired in v2.2. The cards showed bare numbers with no comparison. The rates followed the slicer week while the achievement card was pinned to a week, so the cards could disagree. There was only one area chart. The project table had no recurrence or trend columns. There was no data-reliability signal, no decision section and no navigation. |
| **What changed** | **Headline:** an executive signal line plus the provenance banner. **A — situation:** 8 KPI tiles, each with a context line underneath (prior week, like-for-like comparability, period, basis, movement, scope, evidence base). **B — portfolio health:** a 100% status-mix bar by area; a trend of achievement and critical rate; evidence-quality cards (reporting coverage, not-rated share, no-assessment share, required sources not OK). **C — area intelligence:** a normalised area scorecard and the share of critical exposure by area. **D — executive attention:** a priority-project table with drill-through, plus six recurrence cards. **E — decision support:** rule-based prompts labelled *analytical recommendations — NOT recorded management decisions*. |
| **Why it is better** | Every figure is pinned to the same reporting week. The context lines answer "compared with what?". Data completeness sits beside performance, but is kept visually separate from it. |
| **Questions now answered** | Current performance? Improving or deteriorating? Which areas drive it? Where is the risk? Which projects need attention? How reliable is the data? What should be reviewed this week? |
| **Interactions** | Operation Area slicer added; the week slicer is single-select (Week39). The page navigator was added. Drill-through to Project from the priority table. Clicking a status-bar segment or an area cross-filters the page. |
| **Limitations** | The attention rule, the project-weighted aggregation and the uncapped achievement are pending governance. The decision prompts are not a recorded decision log. |

## 2. Operation Area Performance → Regional Performance Intelligence (`1d14f92274e72e0e1204`)

| | |
|---|---|
| **What was wrong** | Five unpinned cards duplicated the Executive page. Only two comparison bars existed. Trend lines were filtered to the preset area, so areas could not be compared over time. There was no normalisation by project count and no drill path. |
| **What changed** | **A:** a scorecard per area (active projects, reporting coverage, project- and KPI-weighted achievement, on-target / critical / exception rates, attention share, like-for-like change, trend). **B:** four comparison bars. **C:** achievement and critical-rate trends, one line per area. **D:** focus-area risk concentration (departments, KPI domains, projects with drill-through). **E:** an Area → Department → Project → KPI drill-down matrix. |
| **Why it is better** | Areas are compared on rates per rated assessment and per project, so areas with more projects are not favoured. Trends are comparable across all four areas. |
| **Interactions** | **The COA focus-area preset was kept**, because it is an intentional v2.1 design. It is now labelled "Focus area (sections D-E)", and it is set not to filter (NoFilter) the scorecard, the 4 comparison bars and the 2 trend charts. The matrix supports expand/collapse. Drill-through is available from the Projects table. |
| **Limitations** | The matrix goes down to KPI level; on full data, collapse it before exporting. |

## 3. Project & Contractor Performance → Project Performance Intelligence (`c162e60030ed50058770`)

| | |
|---|---|
| **What was wrong** | The header was a raw fact table. There was no project identity summary, no KPI-group diagnostics and no recurrence information. The status chart counted assessments without context. Interaction rules referenced removed visuals. |
| **What changed** | **"Project in focus" banner** plus a profile: contract, contractor (company), consultant (person), area, department, and reporting status. Project status is stated as not in source. **B — health:** 7 cards. **C — diagnostics:** exceptions by KPI group, plus newly / recurring / persistent / resolved / deteriorated / improved cards. **D — history trend.** **E — priority KPI deviations:** value, target, achievement, recurrence class and critical streak. **F — follow-up:** deficiencies and actions. |
| **Preserved exactly** | The drill-through binding on `DimProject[Contract_No]`. The **Back button** (file unchanged). The area and project slicers (files unchanged); the area slicer has no hard-coded area. |
| **Questions now answered** | Which project needs intervention? What drives the deviation? Which KPI groups? Is it isolated or recurring? What is the trend? Who is the contractor? Who is the consultant? What needs follow-up? |
| **Limitations** | Recurrence class and streak need one project in focus (they are blank otherwise). Value and target are averages when several projects are in scope, and the column titles say so. |

## 4. Risk & Exceptions → Risk & Exception Intelligence (`c4f21cceb79835b9c77e`)

| | |
|---|---|
| **What was wrong** | Problem lists with no recurrence logic, no concentration ranking, and no statement that these are KPI exceptions rather than assessed enterprise risks. |
| **What changed** | **Disclaimer banner** (operational KPI exceptions, not formal risks). **A:** risk situation — critical count and rate, newly / recurring (2+) / persistent (3+) / resolved, attention, deteriorated. **B:** trend, plus movement cards (critical with no prior rating, improved, projects deteriorating / improving). **C:** concentration by contractor, department, area and project, each ranked. **D:** management attention queue at project × KPI level, with recurrence class and critical streak, sorted by streak, with drill-through. **E:** indicators driving exposure, and actions. |
| **Logic (verified definitions)** | **Newly critical** = critical now and *rated* on-target / at-risk last week. **Critical with no prior rating** is shown separately (new data is not deterioration). **Recurring** = critical in both weeks. **Persistent** = critical in the selected week and the 2 prior weeks. **Resolved** = critical last week and *rated* non-critical now (missing data is not resolution). **Streak** = consecutive critical weeks; a week without a rating ends the streak. |
| **Interactions** | Slicers kept (consultant, area, project files unchanged). Week is single-select. Drill-through from the queue. |
| **Limitations** | Streak and recurrence are the heaviest measures. Check them with Performance analyzer on full data (checklist PF-1). |

## 5. Page 1 (hidden scratch) → KPI Governance & Readiness (`e2e87abe0a37b616f881`)

| | |
|---|---|
| **What was wrong** | A hidden, unnamed scratch page. Its week slicer was on the disconnected `ReportingWeek` table, so it filtered nothing. It had a Week2 preset, overlapping visuals, and unpinned cards. **No Mandatory KPI page existed in the project.** |
| **Decision** | The page was **kept (same id, same order position)** and repurposed, so the 7-page structure matches the brief without deleting or adding a page. Its KPI performance scatter was retained and restyled. It is now visible. |
| **What changed** | A banner stating that the **34-KPI Mandatory framework is not loaded** (source not supplied). The three concepts are kept separate. **A — governance readiness:** catalogue, governed for rating, not rated, not in log, direction not approved, no target, no owner. **B — data readiness:** readiness status and leading / lagging bars, reporting coverage and readiness-score cards. **C — performance, governed KPIs only:** the scatter and a domain bar. **D — KPI register:** governance state, data state, and achievement shown **only when governed** (otherwise suppressed). |
| **Limitations** | It cannot show mandatory-KPI status until the mandatory framework source is supplied (backlog B-11). |

## 6. Model Assurance → Governance & Model Assurance Control Room (`b3e7f1a2c4d5e6f708192a`, still hidden)

| | |
|---|---|
| **What was wrong** | Sections A–E had accumulated release by release. Source health sat at the bottom. Data completeness was missing. Pending governance decisions were not listed. |
| **What changed** | Reordered into six sections: (1) source availability; (2) data completeness and reporting coverage (new); (3) entity and model integrity; (4) calculation QA gates; (5) governance decisions pending (new counts plus the list of 6 open decisions); (6) reporting limitations. **All existing check cards were kept with their bindings; only their positions changed.** The header states this page is *not operational HSSE performance*. |
| **Limitations** | Still hidden in reading view, by design (an author page). |

---

## Cross-page

- **Week consistency:** every upgraded page uses week-pinned measures and a single-select Week slicer preset to Week39. Slicers are not synced between pages (none were before), so the selected week must be set per page.
- **Navigation:** a page navigator on every upgraded page. The Consultant page is reachable through the navigator and its tab; it was not modified to add one.
- **Landing page:** the report now opens on the Executive Command Center (`activePageName`).
- **Tooltip pages:** none were added. A tooltip page would be an 8th page; it is in the backlog (B-16).
