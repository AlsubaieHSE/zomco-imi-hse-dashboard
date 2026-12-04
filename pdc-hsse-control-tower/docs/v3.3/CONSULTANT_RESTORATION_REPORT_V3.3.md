# Consultant Performance Intelligence - restoration and engineering report V3.3

## 1. Which version is the approved baseline

* The owner confirmed **v2.2, sections A-G** (first introduced in git `e034f3d`) as the approved design (V2.4 restoration report).
* The other candidate, the v2.1 page as received (`154140b`: 15 visuals, 1280 x 720), was rejected by the owner and is not used.
* The V3.2 page (`e5d353e`) compared with `CONSULTANT_APPROVED_BASELINE.json` (60 visuals x type, position, size, z, tab order, formatting, bindings, filters, definition; 61 files): **identical**. The page was therefore never altered between approval and V3.2; it was protected by the release gate.
* Conclusion: the exact approved baseline **is** identified. There was nothing to restore: V3.3 starts from the approved page byte-for-byte and applies the controlled engineering below. This report does not claim a restoration of lost content.

## 2. Functional improvements since approval (outside the page)

* V2.4.1: governed entity master (illustrative consultant names, fictional contractors, governed project names) through Power Query; the page's bindings did not change.
* V3.1 / V3.2: week-39 recovered demonstration data and weeks 1-38 synthetic history; trend visuals in section E now show a 39-week series. Section F still reads 'Governance Pending' / 'Source Not Connected' where no register data exists.
* V3.3: no measure, filter, drill-through or binding change on this page except the presentation type of Management Focus.

## 3. V3.3 engineering (freeze lifted for controlled visual engineering only)

* Filter bar: Consultant, Department and Contractor slicers moved from the 64 px header strip into a 56 px filter bar (3 x 416 px) so full names are selectable; Area and Week stay in the header at the cross-page standard positions.
* A: split into A1 identity row (consultant name 620 px, 16 pt; company; ID; week) and A2 coverage row (4 equal cards + reporting-status card) - fixes `cpi22000000000000a01` and the a02-a09 value truncations.
* B: nine 136 px cards -> B1 five x 248 px and B2 four x 311 px (labels and 'No comparable prior week' fit).
* Management Focus `cpi22000000000000f01`: single-line card -> single-cell word-wrapped table, same measure (only binding-role change on the page: Data -> Values).
* E: cards and notes given the height their wrapped labels need (chart and table stretch with them).
* F: F1 four export cards x 311 px; F2 five register-status cards sized to their longest state at 10 pt.
* Notes and section labels: container padding 2 px top/bottom so labels and notes are not clipped.
* Page height 1720 -> 2152 px (width 1280 unchanged).

## 4. Per-visual comparison (approved v2.2 = V3.2 -> V3.3)

| Visual ID | Type | Approved x,y wxh | V3.3 x,y wxh | Formatting | Bindings | Filters |
|---|---|---|---|---|---|---|
| c1b2c3d4e5f6a7b80001 | textbox | 0,0 1280x72 | 0,0 1280x72 | changed | same | same |
| c1b2c3d4e5f6a7b80002 | slicer | 714,8 130x56 | 946,8 160x56 | same | same | same |
| c1b2c3d4e5f6a7b80004 | slicer | 1146,8 128x56 | 1110,8 164x56 | same | same | same |
| c1b2c3d4e5f6a7b80003 | slicer | 520,8 190x56 | 12,76 416x56 | same | same | same |
| cpi22000000000000s05 | slicer | 848,8 140x56 | 432,76 416x56 | same | same | same |
| cpi22000000000000s06 | slicer | 992,8 150x56 | 852,76 416x56 | same | same | same |
| c8e7d4f6a2b903c1d057 | textbox | 12,76 620x46 | 12,136 620x52 | changed | same | same |
| cpi22000000000000b01 | cardVisual | 636,76 632x46 | 636,136 632x52 | changed | same | same |
| cpi22000000000000l0a | textbox | 12,126 1256x22 | 12,192 1256x22 | changed | same | same |
| cpi22000000000000a01 | cardVisual | 12,148 200x74 | 12,214 620x74 | changed | same | same |
| cpi22000000000000a02 | cardVisual | 216,148 160x74 | 636,214 250x74 | changed | same | same |
| cpi22000000000000a03 | cardVisual | 380,148 90x74 | 890,214 150x74 | changed | same | same |
| cpi22000000000000a08 | cardVisual | 940,148 110x74 | 1044,214 224x74 | changed | same | same |
| cpi22000000000000a04 | cardVisual | 474,148 110x74 | 12,292 235x74 | changed | same | same |
| cpi22000000000000a05 | cardVisual | 588,148 110x74 | 251,292 235x74 | changed | same | same |
| cpi22000000000000a06 | cardVisual | 702,148 130x74 | 490,292 235x74 | changed | same | same |
| cpi22000000000000a07 | cardVisual | 836,148 100x74 | 729,292 235x74 | changed | same | same |
| cpi22000000000000a09 | cardVisual | 1054,148 214x74 | 968,292 300x74 | changed | same | same |
| cpi22000000000000l0b | textbox | 12,228 1256x22 | 12,372 1256x22 | changed | same | same |
| cpi22000000000000b11 | cardVisual | 12,250 136x78 | 12,394 248x86 | changed | same | same |
| c1b2c3d4e5f6a7b80021 | cardVisual | 152,250 136x78 | 264,394 248x86 | changed | same | same |
| c1b2c3d4e5f6a7b80022 | cardVisual | 292,250 136x78 | 516,394 248x86 | changed | same | same |
| cpi22000000000000b14 | cardVisual | 432,250 136x78 | 768,394 248x86 | changed | same | same |
| c1b2c3d4e5f6a7b80023 | cardVisual | 572,250 136x78 | 1020,394 248x86 | changed | same | same |
| cpi22000000000000b16 | cardVisual | 712,250 136x78 | 12,484 311x78 | changed | same | same |
| c1b2c3d4e5f6a7b80024 | cardVisual | 852,250 136x78 | 327,484 311x78 | changed | same | same |
| c1b2c3d4e5f6a7b80025 | cardVisual | 992,250 136x78 | 642,484 311x78 | changed | same | same |
| cpi22000000000000b19 | cardVisual | 1132,250 136x78 | 957,484 311x78 | changed | same | same |
| cpi22000000000000n0b | textbox | 12,330 1256x30 | 12,564 1256x32 | changed | same | same |
| cpi22000000000000f01 | tableEx | 12,364 1256x50 | 12,600 1256x96 | changed | changed | same |
| cpi22000000000000l0d | textbox | 12,420 1256x22 | 12,702 1256x22 | changed | same | same |
| c1b2c3d4e5f6a7b80040 | tableEx | 12,442 1256x290 | 12,724 1256x290 | same | same | same |
| cpi22000000000000l0e | textbox | 12,740 1256x22 | 12,1022 1256x22 | changed | same | same |
| c1b2c3d4e5f6a7b80030 | lineChart | 12,762 628x246 | 12,1044 628x304 | same | same | same |
| cpi22000000000000e01 | cardVisual | 646,762 150x58 | 646,1044 150x76 | changed | same | same |
| cpi22000000000000e02 | cardVisual | 800,762 150x58 | 800,1044 150x76 | changed | same | same |
| cpi22000000000000t0e | tableEx | 954,762 314x246 | 954,1044 314x304 | same | same | same |
| cpi22000000000000e03 | cardVisual | 646,824 150x58 | 646,1124 150x76 | changed | same | same |
| cpi22000000000000e04 | cardVisual | 800,824 150x58 | 800,1124 150x76 | changed | same | same |
| cpi22000000000000e05 | cardVisual | 646,886 150x58 | 646,1204 150x76 | changed | same | same |
| cpi22000000000000e06 | cardVisual | 800,886 150x58 | 800,1204 150x76 | changed | same | same |
| cpi22000000000000e07 | cardVisual | 646,948 150x58 | 646,1284 150x62 | changed | same | same |
| cpi22000000000000e08 | cardVisual | 800,948 150x58 | 800,1284 150x62 | changed | same | same |
| cpi22000000000000l0f | textbox | 12,1016 1256x22 | 12,1356 1256x22 | changed | same | same |
| cpi22000000000000r01 | cardVisual | 12,1038 136x78 | 12,1378 311x78 | changed | same | same |
| cpi22000000000000r02 | cardVisual | 152,1038 136x78 | 327,1378 311x78 | changed | same | same |
| cpi22000000000000r03 | cardVisual | 292,1038 136x78 | 642,1378 311x78 | changed | same | same |
| cpi22000000000000r04 | cardVisual | 432,1038 136x78 | 957,1378 311x78 | changed | same | same |
| cpi22000000000000r05 | cardVisual | 572,1038 136x78 | 12,1460 220x78 | changed | same | same |
| cpi22000000000000r06 | cardVisual | 712,1038 136x78 | 236,1460 220x78 | changed | same | same |
| cpi22000000000000r07 | cardVisual | 852,1038 136x78 | 460,1460 248x78 | changed | same | same |
| cpi22000000000000r08 | cardVisual | 992,1038 136x78 | 712,1460 220x78 | changed | same | same |
| cpi22000000000000r09 | cardVisual | 1132,1038 136x78 | 936,1460 332x78 | changed | same | same |
| cpi22000000000000n0f | textbox | 12,1118 1256x30 | 12,1540 1256x32 | changed | same | same |
| cpi22000000000000l0c | textbox | 12,1154 1256x22 | 12,1578 1256x22 | changed | same | same |
| cpi22000000000000c01 | tableEx | 12,1176 1256x300 | 12,1600 1256x300 | same | same | same |
| cpi22000000000000l0g | textbox | 12,1484 1256x22 | 12,1908 1256x22 | changed | same | same |
| c1b2c3d4e5f6a7b80050 | tableEx | 12,1506 760x200 | 12,1930 760x208 | same | same | same |
| cpi22000000000000g01 | textbox | 778,1506 490x44 | 778,1930 490x52 | changed | same | same |
| cpi22000000000000g02 | tableEx | 778,1552 490x154 | 778,1984 490x154 | same | same | same |

## 5. Gate

* `CONSULTANT_APPROVED_BASELINE.json` is kept unchanged as the historical v2.2 record.
* `CONSULTANT_V3.3_ENGINEERED_BASELINE.json` records the V3.3 page (same structure) for future regression.
* Final visual acceptance of the page remains subject to Power BI Desktop rendering and owner review.
