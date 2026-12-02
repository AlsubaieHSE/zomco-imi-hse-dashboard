# FULL_PROJECT_MASTER — 99 contracts (V2.4.1)

> Project names are **illustrative** power-sector names (`Entity_Source_Type` = *Illustrative project name - not an awarded contract*). They do not claim real contracts, and voltage levels / project types are naming conventions, not technical specifications.

## Where the project master is

| File / query | What it is |
|---|---|
| `Data\master\project_name_catalogue.csv` | Governed name catalogue: 4 Operation Areas × (4 departments + `*`) × 99 slots = 1,980 unique names. Required. |
| `Data\master\projects_master.csv` | FROZEN Contract_No → project bindings. Ships **header-only**; you fill it once (below). Optional. |
| Power Query `Entity_Project_Master` (not loaded) | The full 99-row project master as bound at refresh — the columns of `projects_master.csv` plus the as-exported name and the binding method. |
| Model `DimProject` | One row per Contract_No: Project_Name, Project_Short_Name, Site_Location, Project_Type, Voltage_Level, Operation_Area_Code (`Operating_Area`), Department_Code, Primary_Consultant_ID, Contractor_ID, Project_Status, provenance. |

The 99 Contract_No values exist only in the consultant exports (`Data_Export.csv`), which were not available to this build. So the literal 99-row file cannot be written here without inventing contract numbers — Power BI writes it at the first refresh, and you freeze it.

## Binding rule (deterministic)

1. **Frozen first** — a Contract_No found in `projects_master.csv` takes that row's name and attributes.
2. **Catalogue** — the remaining contracts of each *Operation Area × Department* group are sorted by Contract_No and take free catalogue slots 1, 2, 3 … of that group.
3. A department code that is not in `departments_master.csv` uses the area's `*` group; an Operation Area that is not in the catalogue gives `Unbound project <Contract_No>` (reported as UNMAPPED by `Entity_Master_Review` and `Entity_Normalization_Check`).
4. Operation Area and Department **assignments come from the export unchanged**; the catalogue never moves a contract to another area or department.

Names are unique across the whole catalogue, so two contracts can never show the same project name. Each group has 99 slots, enough even if every contract were in one group.

## Naming conventions

| Department | Project types used (examples) | Voltage convention |
|---|---|---|
| Generals → General & New Business | 380 kV bulk supply points, GIS substations, substation expansion, transformer upgrades, 380 kV OHL, UG cable, network reinforcement, P&C upgrades | 380 kV and the area's sub-transmission level |
| REN → Renewable Energy | Solar PV electrical works, BESS, wind farm electrical infrastructure, collector substations, solar + storage | area sub-transmission level |
| REI → Renewable Energy Interconnection | 380 kV grid interconnection, renewable grid substations, 380 kV interconnection lines, BESS grid connection, export cables | 380 kV / sub-transmission |
| Thermal → Thermal | 380 kV switchyard upgrades, GSU transformer replacement, auxiliary power, CCGT grid connection, thermal P&C | 380 kV / Not specified |

Sub-transmission level per area (illustrative): COA 132 kV, EOA 115 kV, SOA 132 kV, WOA 132 kV. Locations are drawn from the area's own region (e.g. COA: Riyadh, Al Kharj, Sudair, Qassim; EOA: Dammam, Jubail, Al Ahsa; SOA: Abha, Jazan, Najran; WOA: Jeddah, Makkah, Madinah, Yanbu, Tabuk).

## Catalogue preview — the names the first contracts of each group receive

| Group | Slot | Project_Name | Short name | Site | Type | Voltage |
|---|---|---|---|---|---|---|
| COA / Generals | 1 | Riyadh North 380 kV Bulk Supply Point | Riyadh North 380 kV BSP | Riyadh North | Bulk supply point | 380 kV |
| COA / Generals | 2 | Riyadh West 132 kV GIS Substation Construction | Riyadh West 132 kV GIS S/S | Riyadh West | GIS substation construction | 132 kV |
| COA / Generals | 3 | Sudair 132 kV Substation Expansion | Sudair 132 kV S/S Expansion | Sudair | Substation expansion | 132 kV |
| COA / Generals | 4 | Shaqra 380/132 kV Transformer Capacity Upgrade | Shaqra Transformer Upgrade | Shaqra | Transformer capacity upgrade | 380/132 kV |
| COA / Generals | 5 | Afif 380 kV Overhead Transmission Line | Afif 380 kV OHL | Afif | Overhead transmission line | 380 kV |
| COA / REN | 1 | Sudair Solar PV Plant Electrical Works | Sudair Solar PV | Sudair | Solar PV electrical infrastructure | 132 kV |
| COA / REN | 2 | Dawadmi Battery Energy Storage System | Dawadmi BESS | Dawadmi | Battery energy storage system | 132 kV |
| COA / REN | 3 | Rumah Wind Farm Electrical Infrastructure | Rumah Wind Farm | Rumah | Wind farm electrical infrastructure | 132 kV |
| COA / REN | 4 | Al Majmaah Renewable Collector Substation | Al Majmaah Collector S/S | Al Majmaah | Renewable collector substation | 132 kV |
| COA / REN | 5 | Riyadh South Hybrid Solar and Storage Facility | Riyadh South Solar + Storage | Riyadh South | Solar and storage hybrid | 132 kV |
| COA / REI | 1 | Sudair Solar PV 380 kV Grid Interconnection | Sudair PV Interconnection | Sudair | Renewable grid interconnection | 380 kV |
| COA / REI | 2 | Dawadmi 380 kV Renewable Grid Substation | Dawadmi Renewable Grid S/S | Dawadmi | Renewable interconnection substation | 380 kV |
| COA / REI | 3 | Rumah Wind Farm 380 kV Interconnection Line | Rumah Wind 380 kV OHL | Rumah | Overhead interconnection line | 380 kV |
| COA / REI | 4 | Al Majmaah BESS 132 kV Grid Connection | Al Majmaah BESS Connection | Al Majmaah | Battery storage grid connection | 132 kV |
| COA / REI | 5 | Riyadh South Renewable Export Cable Project | Riyadh South RE Export Cable | Riyadh South | Underground export cable | 132 kV |
| COA / Thermal | 1 | Riyadh South Thermal Plant 380 kV Switchyard Upgrade | Riyadh South Thermal Switchyard | Riyadh South | Thermal power infrastructure | 380 kV |
| COA / Thermal | 2 | Buraidah Generator Step-Up Transformer Replacement | Buraidah GSU Transformer | Buraidah | Transformer capacity upgrade | 380 kV |
| COA / Thermal | 3 | Dawadmi Thermal Plant Auxiliary Power Upgrade | Dawadmi Thermal Auxiliary Power | Dawadmi | Thermal power infrastructure | Not specified |
| COA / Thermal | 4 | Diriyah Combined Cycle Plant Grid Connection | Diriyah CCGT Grid Connection | Diriyah | Thermal plant grid connection | 380 kV |
| COA / Thermal | 5 | Al Zulfi Thermal Plant Protection & Control Upgrade | Al Zulfi Thermal P&C | Al Zulfi | Protection and control upgrade | 380 kV |
| COA / * | 1 | Riyadh North Electrical Infrastructure Development | Riyadh North Electrical Infrastructure | Riyadh North | Electrical infrastructure development | Not specified |
| COA / * | 2 | Riyadh West 132 kV Network Development | Riyadh West 132 kV Network | Riyadh West | Electrical infrastructure development | 132 kV |
| COA / * | 3 | Sudair Grid Infrastructure Upgrade | Sudair Grid Upgrade | Sudair | Grid reliability improvement | Not specified |
| COA / * | 4 | Shaqra 132 kV Switching Station | Shaqra 132 kV Switching | Shaqra | Substation construction | 132 kV |
| COA / * | 5 | Afif Power Network Modernisation | Afif Network Modernisation | Afif | Grid reliability improvement | Not specified |
| EOA / Generals | 1 | Dammam 380 kV Bulk Supply Point | Dammam 380 kV BSP | Dammam | Bulk supply point | 380 kV |
| EOA / Generals | 2 | Dhahran 115 kV GIS Substation Construction | Dhahran 115 kV GIS S/S | Dhahran | GIS substation construction | 115 kV |
| EOA / Generals | 3 | Ras Al Khair 115 kV Substation Expansion | Ras Al Khair 115 kV S/S Expansion | Ras Al Khair | Substation expansion | 115 kV |
| EOA / Generals | 4 | Safwa 380/115 kV Transformer Capacity Upgrade | Safwa Transformer Upgrade | Safwa | Transformer capacity upgrade | 380/115 kV |
| EOA / Generals | 5 | Al Mubarraz 380 kV Overhead Transmission Line | Al Mubarraz 380 kV OHL | Al Mubarraz | Overhead transmission line | 380 kV |
| EOA / REN | 1 | Al Ahsa Solar PV Plant Electrical Works | Al Ahsa Solar PV | Al Ahsa | Solar PV electrical infrastructure | 115 kV |
| EOA / REN | 2 | Salwa Battery Energy Storage System | Salwa BESS | Salwa | Battery energy storage system | 115 kV |
| EOA / REN | 3 | Al Uqair Wind Farm Electrical Infrastructure | Al Uqair Wind Farm | Al Uqair | Wind farm electrical infrastructure | 115 kV |
| EOA / REN | 4 | Dammam North Renewable Collector Substation | Dammam North Collector S/S | Dammam North | Renewable collector substation | 115 kV |
| EOA / REN | 5 | Jubail Hybrid Solar and Storage Facility | Jubail Solar + Storage | Jubail | Solar and storage hybrid | 115 kV |
| EOA / REI | 1 | Al Ahsa Solar PV 380 kV Grid Interconnection | Al Ahsa PV Interconnection | Al Ahsa | Renewable grid interconnection | 380 kV |
| EOA / REI | 2 | Salwa 380 kV Renewable Grid Substation | Salwa Renewable Grid S/S | Salwa | Renewable interconnection substation | 380 kV |
| EOA / REI | 3 | Al Uqair Wind Farm 380 kV Interconnection Line | Al Uqair Wind 380 kV OHL | Al Uqair | Overhead interconnection line | 380 kV |
| EOA / REI | 4 | Dammam North BESS 115 kV Grid Connection | Dammam North BESS Connection | Dammam North | Battery storage grid connection | 115 kV |
| EOA / REI | 5 | Jubail Renewable Export Cable Project | Jubail RE Export Cable | Jubail | Underground export cable | 115 kV |
| EOA / Thermal | 1 | Ras Al Khair Thermal Plant 380 kV Switchyard Upgrade | Ras Al Khair Thermal Switchyard | Ras Al Khair | Thermal power infrastructure | 380 kV |
| EOA / Thermal | 2 | Ras Tanura Generator Step-Up Transformer Replacement | Ras Tanura GSU Transformer | Ras Tanura | Transformer capacity upgrade | 380 kV |
| EOA / Thermal | 3 | Qatif Thermal Plant Auxiliary Power Upgrade | Qatif Thermal Auxiliary Power | Qatif | Thermal power infrastructure | Not specified |
| EOA / Thermal | 4 | Khobar Combined Cycle Plant Grid Connection | Khobar CCGT Grid Connection | Khobar | Thermal plant grid connection | 380 kV |
| EOA / Thermal | 5 | Safwa Thermal Plant Protection & Control Upgrade | Safwa Thermal P&C | Safwa | Protection and control upgrade | 380 kV |
| EOA / * | 1 | Dammam Electrical Infrastructure Development | Dammam Electrical Infrastructure | Dammam | Electrical infrastructure development | Not specified |
| EOA / * | 2 | Dhahran 115 kV Network Development | Dhahran 115 kV Network | Dhahran | Electrical infrastructure development | 115 kV |
| EOA / * | 3 | Ras Al Khair Grid Infrastructure Upgrade | Ras Al Khair Grid Upgrade | Ras Al Khair | Grid reliability improvement | Not specified |
| EOA / * | 4 | Safwa 115 kV Switching Station | Safwa 115 kV Switching | Safwa | Substation construction | 115 kV |
| EOA / * | 5 | Al Mubarraz Power Network Modernisation | Al Mubarraz Network Modernisation | Al Mubarraz | Grid reliability improvement | Not specified |
| SOA / Generals | 1 | Abha 380 kV Bulk Supply Point | Abha 380 kV BSP | Abha | Bulk supply point | 380 kV |
| SOA / Generals | 2 | Sabya 132 kV GIS Substation Construction | Sabya 132 kV GIS S/S | Sabya | GIS substation construction | 132 kV |
| SOA / Generals | 3 | Najran 132 kV Substation Expansion | Najran 132 kV S/S Expansion | Najran | Substation expansion | 132 kV |
| SOA / Generals | 4 | Al Namas 380/132 kV Transformer Capacity Upgrade | Al Namas Transformer Upgrade | Al Namas | Transformer capacity upgrade | 380/132 kV |
| SOA / Generals | 5 | Sarat Abidah 380 kV Overhead Transmission Line | Sarat Abidah 380 kV OHL | Sarat Abidah | Overhead transmission line | 380 kV |
| SOA / REN | 1 | Najran Solar PV Plant Electrical Works | Najran Solar PV | Najran | Solar PV electrical infrastructure | 132 kV |
| SOA / REN | 2 | Tathlith Battery Energy Storage System | Tathlith BESS | Tathlith | Battery energy storage system | 132 kV |
| SOA / REN | 3 | Sarat Abidah Wind Farm Electrical Infrastructure | Sarat Abidah Wind Farm | Sarat Abidah | Wind farm electrical infrastructure | 132 kV |
| SOA / REN | 4 | Khamis Mushait Renewable Collector Substation | Khamis Mushait Collector S/S | Khamis Mushait | Renewable collector substation | 132 kV |
| SOA / REN | 5 | Samtah Hybrid Solar and Storage Facility | Samtah Solar + Storage | Samtah | Solar and storage hybrid | 132 kV |
| SOA / REI | 1 | Najran Solar PV 380 kV Grid Interconnection | Najran PV Interconnection | Najran | Renewable grid interconnection | 380 kV |
| SOA / REI | 2 | Tathlith 380 kV Renewable Grid Substation | Tathlith Renewable Grid S/S | Tathlith | Renewable interconnection substation | 380 kV |
| SOA / REI | 3 | Sarat Abidah Wind Farm 380 kV Interconnection Line | Sarat Abidah Wind 380 kV OHL | Sarat Abidah | Overhead interconnection line | 380 kV |
| SOA / REI | 4 | Khamis Mushait BESS 132 kV Grid Connection | Khamis Mushait BESS Connection | Khamis Mushait | Battery storage grid connection | 132 kV |
| SOA / REI | 5 | Samtah Renewable Export Cable Project | Samtah RE Export Cable | Samtah | Underground export cable | 132 kV |
| SOA / Thermal | 1 | Jazan Thermal Plant 380 kV Switchyard Upgrade | Jazan Thermal Switchyard | Jazan | Thermal power infrastructure | 380 kV |
| SOA / Thermal | 2 | Najran Generator Step-Up Transformer Replacement | Najran GSU Transformer | Najran | Transformer capacity upgrade | 380 kV |
| SOA / Thermal | 3 | Abha Thermal Plant Auxiliary Power Upgrade | Abha Thermal Auxiliary Power | Abha | Thermal power infrastructure | Not specified |
| SOA / Thermal | 4 | Bisha Combined Cycle Plant Grid Connection | Bisha CCGT Grid Connection | Bisha | Thermal plant grid connection | 380 kV |
| SOA / Thermal | 5 | Ahad Rafidah Thermal Plant Protection & Control Upgrade | Ahad Rafidah Thermal P&C | Ahad Rafidah | Protection and control upgrade | 380 kV |
| SOA / * | 1 | Abha Electrical Infrastructure Development | Abha Electrical Infrastructure | Abha | Electrical infrastructure development | Not specified |
| SOA / * | 2 | Sabya 132 kV Network Development | Sabya 132 kV Network | Sabya | Electrical infrastructure development | 132 kV |
| SOA / * | 3 | Najran Grid Infrastructure Upgrade | Najran Grid Upgrade | Najran | Grid reliability improvement | Not specified |
| SOA / * | 4 | Al Namas 132 kV Switching Station | Al Namas 132 kV Switching | Al Namas | Substation construction | 132 kV |
| SOA / * | 5 | Sarat Abidah Power Network Modernisation | Sarat Abidah Network Modernisation | Sarat Abidah | Grid reliability improvement | Not specified |
| WOA / Generals | 1 | Jeddah North 380 kV Bulk Supply Point | Jeddah North 380 kV BSP | Jeddah North | Bulk supply point | 380 kV |
| WOA / Generals | 2 | Makkah 132 kV GIS Substation Construction | Makkah 132 kV GIS S/S | Makkah | GIS substation construction | 132 kV |
| WOA / Generals | 3 | Rabigh 132 kV Substation Expansion | Rabigh 132 kV S/S Expansion | Rabigh | Substation expansion | 132 kV |
| WOA / Generals | 4 | Al Lith 380/132 kV Transformer Capacity Upgrade | Al Lith Transformer Upgrade | Al Lith | Transformer capacity upgrade | 380/132 kV |
| WOA / Generals | 5 | Al Ula 380 kV Overhead Transmission Line | Al Ula 380 kV OHL | Al Ula | Overhead transmission line | 380 kV |
| WOA / REN | 1 | Tabuk Solar PV Plant Electrical Works | Tabuk Solar PV | Tabuk | Solar PV electrical infrastructure | 132 kV |
| WOA / REN | 2 | Duba Battery Energy Storage System | Duba BESS | Duba | Battery energy storage system | 132 kV |
| WOA / REN | 3 | Haql Wind Farm Electrical Infrastructure | Haql Wind Farm | Haql | Wind farm electrical infrastructure | 132 kV |
| WOA / REN | 4 | Khulais Renewable Collector Substation | Khulais Collector S/S | Khulais | Renewable collector substation | 132 kV |
| WOA / REN | 5 | Jeddah East Hybrid Solar and Storage Facility | Jeddah East Solar + Storage | Jeddah East | Solar and storage hybrid | 132 kV |
| WOA / REI | 1 | Tabuk Solar PV 380 kV Grid Interconnection | Tabuk PV Interconnection | Tabuk | Renewable grid interconnection | 380 kV |
| WOA / REI | 2 | Duba 380 kV Renewable Grid Substation | Duba Renewable Grid S/S | Duba | Renewable interconnection substation | 380 kV |
| WOA / REI | 3 | Haql Wind Farm 380 kV Interconnection Line | Haql Wind 380 kV OHL | Haql | Overhead interconnection line | 380 kV |
| WOA / REI | 4 | Khulais BESS 132 kV Grid Connection | Khulais BESS Connection | Khulais | Battery storage grid connection | 132 kV |
| WOA / REI | 5 | Jeddah East Renewable Export Cable Project | Jeddah East RE Export Cable | Jeddah East | Underground export cable | 132 kV |
| WOA / Thermal | 1 | Rabigh Thermal Plant 380 kV Switchyard Upgrade | Rabigh Thermal Switchyard | Rabigh | Thermal power infrastructure | 380 kV |
| WOA / Thermal | 2 | Al Lith Generator Step-Up Transformer Replacement | Al Lith GSU Transformer | Al Lith | Transformer capacity upgrade | 380 kV |
| WOA / Thermal | 3 | Duba Thermal Plant Auxiliary Power Upgrade | Duba Thermal Auxiliary Power | Duba | Thermal power infrastructure | Not specified |
| WOA / Thermal | 4 | Madinah Combined Cycle Plant Grid Connection | Madinah CCGT Grid Connection | Madinah | Thermal plant grid connection | 380 kV |
| WOA / Thermal | 5 | Thuwal Thermal Plant Protection & Control Upgrade | Thuwal Thermal P&C | Thuwal | Protection and control upgrade | 380 kV |
| WOA / * | 1 | Jeddah North Electrical Infrastructure Development | Jeddah North Electrical Infrastructure | Jeddah North | Electrical infrastructure development | Not specified |
| WOA / * | 2 | Makkah 132 kV Network Development | Makkah 132 kV Network | Makkah | Electrical infrastructure development | 132 kV |
| WOA / * | 3 | Rabigh Grid Infrastructure Upgrade | Rabigh Grid Upgrade | Rabigh | Grid reliability improvement | Not specified |
| WOA / * | 4 | Al Lith 132 kV Switching Station | Al Lith 132 kV Switching | Al Lith | Substation construction | 132 kV |
| WOA / * | 5 | Al Ula Power Network Modernisation | Al Ula Network Modernisation | Al Ula | Grid reliability improvement | Not specified |

All 1,980 entries: `Data\master\project_name_catalogue.csv`. Longest name: 60 characters.

## Freeze the 99 names (once, after the first successful refresh)

1. Power BI Desktop → **Home → Transform data**. In the Queries pane click **Entity_Project_Master** (99 rows).
2. Check **Project_Binding_Method**: every row should read `Catalogue: …` (first time) — no `UNBOUND`.
3. Right-click the table icon at the top-left corner of the preview grid → **Copy Entire Table**.
4. Excel → new workbook → select all cells → **Format Cells → Text** (keeps Contract_No exactly as exported, e.g. leading zeros) → paste.
5. **File → Save As → CSV UTF-8 (Comma delimited)** → `<pDataRoot>\master\projects_master.csv` (replace the header-only file).
6. Back in Desktop: **Close & Apply → Refresh**. In `Entity_Project_Master`, every row now reads `Frozen: projects_master.csv`.

From then on the names never move, even if contracts are added. New contracts take the next free catalogue slot of their group; freeze again to keep them.
To rename a project, edit its row in `projects_master.csv` (names must stay unique) and refresh. Never type names into a visual.

## Columns of projects_master.csv

`Contract_No, Project_Name, Project_Short_Name, Site_Location, Project_Type, Voltage_Level, Operation_Area_Code, Department_Code, Consultant_ID, Contractor_ID, Project_Status, Entity_Source_Type`

The model reads Contract_No, the six name/attribute columns, Project_Status and Entity_Source_Type. Operation_Area_Code, Department_Code, Consultant_ID and Contractor_ID are written for reference only: the assignments always come from the export, so a frozen file can never re-assign a contract.
