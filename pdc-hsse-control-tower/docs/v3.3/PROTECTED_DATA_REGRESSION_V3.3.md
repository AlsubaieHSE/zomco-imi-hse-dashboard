# Protected data regression V3.3

V3.3 changes no data. The package carries the V3.2 data root and the twenty week-39 workbooks byte-for-byte; the package builder re-hashes every copied file against this list and refuses to package on any difference.

| Measure | Expected (V3.2) | Found | Result |
|---|---|---|---|
| records | 474903 | 474903 | PASS |
| w39_records | 12177 | 12177 | PASS |
| projects | 99 | 99 | PASS |
| consultants | 20 | 20 | PASS |
| contractors | 12 | 12 | PASS |
| kpis | 123 | 123 | PASS |
| weeks | 39 | 39 | PASS |
| workbooks | 20 | 20 | PASS |

* Data-root files hashed: 52; workbooks hashed: 20.
* Protected-data fingerprint (SHA-256 over all file hashes): `4f64242527dc5ea9dc59b43b8409a2f369732b4ff25ca7590256a542974d3e7c`.
* Synthetic-data disclosure unchanged: every row Demo_Flag = DEMO; the provenance banner measure and its placement on every page are unchanged.
* File list with SHA-256: `PROTECTED_DATA_FILES_V3.2.json`.
