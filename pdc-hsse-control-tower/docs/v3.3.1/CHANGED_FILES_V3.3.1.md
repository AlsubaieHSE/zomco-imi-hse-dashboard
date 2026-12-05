# V3.3.1 - changed files

Baseline: V3.3 release (commit `f4b56c1`). Package path prefix: `PDC_HSSE_Executive_Control_Tower_V3.3/01_PowerBI_Project/PDC_KPI_Dashboard.SemanticModel/definition/`.

| File | V3.3 SHA-256 | V3.3.1 SHA-256 | Bytes V3.3 -> V3.3.1 | Change |
|---|---|---|---|---|
| `expressions.tmdl` | `4a59c0d4d98161f28e6ca8a69fbc8c989b56d60e0ab949b46c921d6e2928b6bb` | `6a74efc9e7a0b6cd580595aaf442dbfe9c6b3967dc39c89b1a7efd4adc5894ee` | 51,850 -> 58,026 | fnReadEntityMaster + fnRequireUniqueKeys (new); 7 Entity_*_Raw loaders without silent try; FactData_Raw via Folder.Files(DataRoot); Entity_Resolution_Gate (new, not loaded) |
| `model.tmdl` | `d2737ba820d16ee64ab1abc85dc986315951be839cebf8be233dda2dc2abac08` | `730bd9d3877c951cd0972c79e859940eca641bc2124d20a6fd30b9c8b139c5ff` | 2,033 -> 2,101 | PBI_QueryOrder annotation lists the 3 new queries (no other change) |
| `tables/Source_Health.tmdl` | `11c3d1fdb595d389cb1b653782c39e35d1c10ee9e57b4ebfdc76513e56db25b0` | `5cd75f92e977621e46bd51b02a79002d7348748eb8d5f5f6359f2058dfa1d9c7` | 12,052 -> 11,973 | CsvCheck for the 7 masters runs fnReadEntityMaster and reports its error message |

Unchanged: every other file of the project (report pages, visuals, theme, bookmarks, all other tables, measures, relationships, columns) and all data files. Line endings (CRLF) and encoding (UTF-8, no BOM) preserved.

Repository tools added: `tools/apply_v331_entity_fix.py` (deterministic patch; refuses non-V3.3 input), `tools/qa/entity_resolution_gate.py` (runtime-replica gate), `tools/build_v331_hotfix.py` (package + verification).
