# Visual QA report V3.3 (static)

Overall static gate: **PASS**. Power BI Desktop rendering: **NOT TESTED**.

| Gate | Check | Result | Findings |
|---|---|---|---|
| G1 | off-canvas | PASS | 0 |
| G2 | overlap (header-band layering documented) | PASS | 0 |
| G3 | content grid 12..1268 | PASS | 0 |
| G4 | card family height / width | PASS | 0 |
| G5 | text fit (predicted) | PASS | 0 |
| G6 | field bindings resolve in the model | PASS | 0 |
| G7 | navigation, drill-through, Back, interactions, page order | PASS | 0 |
| G8 | slicer standard, no saved entity literals | PASS | 0 |

## Negative controls (faults injected into throw-away copies; the final report carries none)

| Injected fault | Expected gate | Caught | Evidence |
|---|---|---|---|
| overlap | G2 | True | Consultant Performance Intelligence: cpi22000000000000a01 overlaps cpi22000000000000a02 |
| off-canvas | G1 | True | Consultant Performance Intelligence: cpi22000000000000a08 outside canvas 1280x2152 |
| unequal card family | G4 | True | Consultant Performance Intelligence: card row y=394 has unequal heights [76, 86] |
| invalid binding | G6 | True | Consultant Performance Intelligence: unresolved reference Measure[Nonexistent Measure V33] |
| insufficient text width (a01 = 200 px) | G5 | True | Consultant Performance Intelligence: cpi22000000000000a01 card value [Consultant Display Name] 16pt (single li |
| broken drill-through | G7 | True | Project & Contractor Performance: drill-through page has no parameters |
| Back button removed | G7 | True | Project & Contractor Performance: drill-through page has no Back button |

## Other static checks

* PBIR JSON schema validation (`tools/qa/schema_validate.py`): see `SCHEMA_VALIDATION_V3.3.json`.
* Formatting properties (`tools/qa/format_props_check.py`): every new (visual type, object, property) is used by the V3.2 report or catalogued in the Power BI base theme; see `FORMAT_PROPERTIES_CHECK_V3.3.txt`.
* Layering: the only overlaps are slicers / the Back button on the full-bleed header textbox (y < 72), as in V3.2.
