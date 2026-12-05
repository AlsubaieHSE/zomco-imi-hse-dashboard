# V3.3.1 - regression verification

| Gate | Result | Evidence |
|---|---|---|
| entity_resolution_gate | PASS | TOTAL UNMATCHED 0 GATE PASS |
| m_lint | PASS | M lint: 44 M queries/partitions parsed, 0 finding(s) -> PASS |
| tmdl_semantic | PASS | {"fail": 0, "warn": 0} measures 177 fieldrefs 496 bookmarks 0 |
| pbir_schema | PASS | files 330 pass 284 fail 0 warn(no $schema) 46 |
| v33_visual_qa | PASS | OVERALL PASS |
| V3.3 fingerprints (geometry / formatting / bindings) | PASS | `c5efdd50` / `70cb0990` / `5c7a057f` = V3.3 |
| Structure | PASS | 7 pages, 269 visuals, 177 measures, 16 relationships, 474,903 records, 39 weeks, 40 export files; report files changed: 0; model files changed: expressions.tmdl, model.tmdl, tables/Source_Health.tmdl |

Week 39 and history values, assignments and calculations: data files are not part of the hotfix and are not modified; DAX, columns and relationships are unchanged; FactData_Raw reads the same 40 export files (474,903 rows).

**Power BI Desktop refresh: NOT PERFORMED** by the developer - owner checklist in `INSTALL_REFRESH_ROLLBACK_V3.3.1.md`.
