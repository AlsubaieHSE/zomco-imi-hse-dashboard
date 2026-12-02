"""Governed entity master for the PDC HSSE Control Tower (V2.4.1).

Single definition of every entity display name. Writes:
  entity_master/consultants_master.csv        Consultant_ID -> person name (owner-approved illustrative mapping)
  entity_master/contractors_master.csv        Contractor_ID -> FICTIONAL company name (synthetic performance data)
  entity_master/contractor_source_map.csv     exported placeholder name -> Contractor_ID (before -> after)
  entity_master/departments_master.csv        Department_Code -> display label (code preserved)
  entity_master/operation_areas_master.csv    Operation_Area_Code -> full name (code preserved)
  entity_master/project_name_catalogue.csv    Operation Area x Department x slot -> illustrative project name
  entity_master/projects_master.csv           Contract_No -> project (FROZEN bindings; header only until frozen)
  entity_master/entity_master.csv / .json     consolidated export of all of the above (generated - do not edit)
  docs/entity_master/contractors_reference_list.csv   real-company reference list - NOT assigned, NEVER joined
Every file is plain ASCII CSV (UTF-8 compatible) so Excel and Power Query read it identically.
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "entity_master")
REF = os.path.join(ROOT, "docs", "entity_master")

# ---------------------------------------------------------------- consultants (owner-approved, locked)
CONSULTANTS = [
    ("CNS-01", "Faisal Ahmed Al-Qahtani"), ("CNS-02", "Abdullah Fawaz Al-Harbi"), ("CNS-03", "Khalid Mohammed Al-Dosari"),
    ("CNS-04", "Omar Saad Al-Shammari"), ("CNS-05", "Ahmed Nasser Al-Otaibi"), ("CNS-06", "Abdulrahman Saleh Al-Zahrani"),
    ("CNS-07", "Sultan Fahad Al-Mutairi"), ("CNS-08", "Turki Ibrahim Al-Ghamdi"), ("CNS-09", "Nawaf Ali Al-Rashidi"),
    ("CNS-10", "Majed Abdullah Al-Shehri"), ("CNS-11", "Yasser Hassan Al-Yami"), ("CNS-12", "Fahad Mansour Al-Anazi"),
    ("CNS-13", "Bandar Saud Al-Subaie"), ("CNS-14", "Mishal Abdulaziz Al-Dossary"), ("CNS-15", "Saud Mohammed Al-Otaibi"),
    ("CNS-16", "Ibrahim Khalid Al-Ghamdi"), ("CNS-17", "Ziyad Ahmed Al-Qahtani"), ("CNS-18", "Abdulaziz Nasser Al-Harbi"),
    ("CNS-19", "Mohammed Faisal Al-Shammari"), ("CNS-20", "Saleh Abdullah Al-Zahrani"),
]
CONSULTANT_SOURCE_TYPE = "Illustrative person name (owner-approved display mapping) - not a verified personnel record"

# ---------------------------------------------------------------- contractors: fictional names for synthetic data
# A-L initials mirror the exported placeholders "Demo Contractor A..L" so before/after stays traceable.
CONTRACTORS = [
    ("CTR-01", "Arvanta Power Contracting", "Arvanta"), ("CTR-02", "Belmora Grid Works", "Belmora"),
    ("CTR-03", "Corvessa Electrical Projects", "Corvessa"), ("CTR-04", "Dalvento Energy Contracting", "Dalvento"),
    ("CTR-05", "Estrava Power & Grid", "Estrava"), ("CTR-06", "Falcora Utility Contracting", "Falcora"),
    ("CTR-07", "Grivane Electromechanical", "Grivane"), ("CTR-08", "Halvora Infrastructure", "Halvora"),
    ("CTR-09", "Isoren Power Systems", "Isoren"), ("CTR-10", "Jorvane Grid Services", "Jorvane"),
    ("CTR-11", "Kestora Engineering", "Kestora"), ("CTR-12", "Lunavex Energy Projects", "Lunavex"),
]
FICTIONAL = " (fictional)"
CONTRACTOR_SOURCE_TYPE = "Fictional company name for synthetic performance data - any resemblance to a real organisation is unintended"
REFERENCE_COMPANIES = [  # owner-supplied reference list: real organisations, NOT assigned to any contract
    ("CTR-01", "alfanar Projects"), ("CTR-02", "Al-Gihaz Contracting"), ("CTR-03", "AbdulAli Al-Ajmi Company"),
    ("CTR-04", "Haif Company"), ("CTR-05", "Nesma Infrastructure & Technology"), ("CTR-06", "Larsen & Toubro"),
    ("CTR-07", "National Contracting Company (NCC)"), ("CTR-08", "Al-Sharif Contracting"), ("CTR-09", "Al-Osais International Holding"),
    ("CTR-10", "MAETEL Saudi Arabia"), ("CTR-11", "Danway Saudi Arabia"), ("CTR-12", "Siemens Energy Saudi Arabia"),
]

# ---------------------------------------------------------------- departments and operation areas (codes preserved)
DEPARTMENTS = [
    ("Generals", "General & New Business", "General & New Business"),
    ("REN", "Renewable Energy", "Renewable Energy"),
    ("REI", "Renewable Energy Interconnection", "Renewable Interconnection"),
    ("Thermal", "Thermal", "Thermal"),
]
LABEL_SOURCE_TYPE = "Governed display label - technical code preserved"
AREAS = [("COA", "Central Operation Area", "Central"), ("EOA", "Eastern Operation Area", "Eastern"),
         ("SOA", "Southern Operation Area", "Southern"), ("WOA", "Western Operation Area", "Western")]

# ---------------------------------------------------------------- project name catalogue
HV = {"COA": "132", "EOA": "115", "SOA": "132", "WOA": "132"}   # illustrative sub-transmission level per area
LOCATIONS = {
    "COA": ["Riyadh North", "Riyadh East", "Riyadh South", "Riyadh West", "Diriyah", "Al Kharj", "Sudair", "Al Majmaah",
            "Al Zulfi", "Shaqra", "Al Quwaiyah", "Dawadmi", "Afif", "Hotat Bani Tamim", "Buraidah", "Unaizah", "Ar Rass",
            "Al Bukayriyah", "Al Muzahimiyah", "Thadiq", "Rumah", "Al Ghat"],
    "EOA": ["Dammam", "Dammam North", "Khobar", "Dhahran", "Jubail", "Jubail Industrial", "Ras Al Khair", "Qatif", "Ras Tanura",
            "Safwa", "Al Ahsa", "Hofuf", "Al Mubarraz", "Abqaiq", "Al Nairiyah", "Hafr Al Batin", "Khafji", "Salwa",
            "Udhailiyah", "Al Uqair"],
    "SOA": ["Abha", "Khamis Mushait", "Jazan", "Sabya", "Abu Arish", "Samtah", "Najran", "Sharurah", "Bisha", "Al Namas",
            "Muhayil Asir", "Ahad Rafidah", "Sarat Abidah", "Tathlith", "Baish", "Al Darb", "Rijal Alma", "Habuna"],
    "WOA": ["Jeddah North", "Jeddah South", "Jeddah East", "Makkah", "Madinah", "Yanbu", "Rabigh", "Taif", "Tabuk", "Al Lith",
            "Al Qunfudhah", "Thuwal", "Al Ula", "Duba", "Al Wajh", "Umluj", "Badr", "Khulais", "Al Jumum", "Haql"],
}
PREFERRED = {  # plausible sites first for plant-type departments, then the rest of the area
    ("COA", "Thermal"): ["Riyadh South", "Riyadh East", "Al Kharj", "Buraidah", "Unaizah", "Al Quwaiyah", "Dawadmi", "Riyadh North"],
    ("EOA", "Thermal"): ["Ras Al Khair", "Jubail Industrial", "Dammam North", "Ras Tanura", "Al Ahsa", "Hofuf", "Qatif", "Abqaiq"],
    ("SOA", "Thermal"): ["Jazan", "Baish", "Abu Arish", "Najran", "Khamis Mushait", "Sabya"],
    ("WOA", "Thermal"): ["Rabigh", "Yanbu", "Jeddah South", "Al Lith", "Makkah", "Al Qunfudhah", "Duba"],
    ("COA", "REN"): ["Sudair", "Al Kharj", "Afif", "Dawadmi", "Al Quwaiyah", "Shaqra", "Rumah", "Al Ghat", "Thadiq", "Al Majmaah"],
    ("EOA", "REN"): ["Al Ahsa", "Al Nairiyah", "Hafr Al Batin", "Salwa", "Udhailiyah", "Abqaiq", "Al Uqair", "Khafji"],
    ("SOA", "REN"): ["Najran", "Sharurah", "Bisha", "Tathlith", "Habuna", "Jazan", "Sarat Abidah", "Ahad Rafidah"],
    ("WOA", "REN"): ["Tabuk", "Madinah", "Al Ula", "Duba", "Al Wajh", "Umluj", "Haql", "Taif", "Badr", "Khulais"],
}
for a in AREAS:  # REI (interconnection) shares the renewable sites
    PREFERRED[(a[0], "REI")] = PREFERRED[(a[0], "REN")]
TEMPLATES = {  # (name, short name, project type, voltage) - {loc}, {hv}
    "Generals": [
        ("{loc} 380 kV Bulk Supply Point", "{loc} 380 kV BSP", "Bulk supply point", "380 kV"),
        ("{loc} {hv} kV GIS Substation Construction", "{loc} {hv} kV GIS S/S", "GIS substation construction", "{hv} kV"),
        ("{loc} {hv} kV Substation Expansion", "{loc} {hv} kV S/S Expansion", "Substation expansion", "{hv} kV"),
        ("{loc} 380/{hv} kV Transformer Capacity Upgrade", "{loc} Transformer Upgrade", "Transformer capacity upgrade", "380/{hv} kV"),
        ("{loc} 380 kV Overhead Transmission Line", "{loc} 380 kV OHL", "Overhead transmission line", "380 kV"),
        ("{loc} {hv} kV Underground Cable Project", "{loc} {hv} kV UG Cable", "Underground cable", "{hv} kV"),
        ("{loc} Transmission Network Reinforcement", "{loc} Network Reinforcement", "Transmission network reinforcement", "380/{hv} kV"),
        ("{loc} {hv} kV Protection & Control Upgrade", "{loc} P&C Upgrade", "Protection and control upgrade", "{hv} kV"),
        ("{loc} Grid Reliability Improvement", "{loc} Grid Reliability", "Grid reliability improvement", "{hv} kV"),
        ("{loc} {hv} kV Substation Construction", "{loc} {hv} kV S/S", "Substation construction", "{hv} kV"),
    ],
    "REN": [
        ("{loc} Solar PV Plant Electrical Works", "{loc} Solar PV", "Solar PV electrical infrastructure", "{hv} kV"),
        ("{loc} Battery Energy Storage System", "{loc} BESS", "Battery energy storage system", "{hv} kV"),
        ("{loc} Wind Farm Electrical Infrastructure", "{loc} Wind Farm", "Wind farm electrical infrastructure", "{hv} kV"),
        ("{loc} Renewable Collector Substation", "{loc} Collector S/S", "Renewable collector substation", "{hv} kV"),
        ("{loc} Hybrid Solar and Storage Facility", "{loc} Solar + Storage", "Solar and storage hybrid", "{hv} kV"),
        ("{loc} Renewable Site Electrical Infrastructure", "{loc} RE Site Electrical", "Renewable electrical infrastructure", "{hv} kV"),
    ],
    "REI": [
        ("{loc} Solar PV 380 kV Grid Interconnection", "{loc} PV Interconnection", "Renewable grid interconnection", "380 kV"),
        ("{loc} 380 kV Renewable Grid Substation", "{loc} Renewable Grid S/S", "Renewable interconnection substation", "380 kV"),
        ("{loc} Wind Farm 380 kV Interconnection Line", "{loc} Wind 380 kV OHL", "Overhead interconnection line", "380 kV"),
        ("{loc} BESS {hv} kV Grid Connection", "{loc} BESS Connection", "Battery storage grid connection", "{hv} kV"),
        ("{loc} Renewable Export Cable Project", "{loc} RE Export Cable", "Underground export cable", "{hv} kV"),
        ("{loc} Renewable Interconnection P&C Upgrade", "{loc} RE P&C Upgrade", "Protection and control upgrade", "{hv} kV"),
    ],
    "Thermal": [
        ("{loc} Thermal Plant 380 kV Switchyard Upgrade", "{loc} Thermal Switchyard", "Thermal power infrastructure", "380 kV"),
        ("{loc} Generator Step-Up Transformer Replacement", "{loc} GSU Transformer", "Transformer capacity upgrade", "380 kV"),
        ("{loc} Thermal Plant Auxiliary Power Upgrade", "{loc} Thermal Auxiliary Power", "Thermal power infrastructure", "Not specified"),
        ("{loc} Combined Cycle Plant Grid Connection", "{loc} CCGT Grid Connection", "Thermal plant grid connection", "380 kV"),
        ("{loc} Thermal Plant Protection & Control Upgrade", "{loc} Thermal P&C", "Protection and control upgrade", "380 kV"),
        ("{loc} Thermal Plant Electrical Infrastructure", "{loc} Thermal Electrical", "Electrical infrastructure development", "Not specified"),
    ],
    "*": [  # used ONLY for a department code that is not in departments_master.csv
        ("{loc} Electrical Infrastructure Development", "{loc} Electrical Infrastructure", "Electrical infrastructure development", "Not specified"),
        ("{loc} {hv} kV Network Development", "{loc} {hv} kV Network", "Electrical infrastructure development", "{hv} kV"),
        ("{loc} Grid Infrastructure Upgrade", "{loc} Grid Upgrade", "Grid reliability improvement", "Not specified"),
        ("{loc} {hv} kV Switching Station", "{loc} {hv} kV Switching", "Substation construction", "{hv} kV"),
        ("{loc} Power Network Modernisation", "{loc} Network Modernisation", "Grid reliability improvement", "Not specified"),
        ("{loc} Substation Civil and Electrical Works", "{loc} S/S Civil & Electrical", "Substation construction", "Not specified"),
        ("{loc} Electrical Interface Works", "{loc} Interface Works", "Electrical infrastructure development", "Not specified"),
    ],
}
SLOTS_PER_GROUP = 99          # enough for ALL contracts to fall in one Operation Area x Department group
PROJECT_SOURCE_TYPE = "Illustrative project name - not an awarded contract"
PLACEHOLDER_WORDS = ("demo", "test", "sample", "placeholder", "dummy")

def catalogue():
    rows = []
    for area, _, _ in AREAS:
        for dept in list(TEMPLATES):
            tpls = TEMPLATES[dept]
            locs = PREFERRED.get((area, dept), []) + [l for l in LOCATIONS[area] if l not in PREFERRED.get((area, dept), [])]
            L, T = len(locs), len(tpls)
            assert L * T >= SLOTS_PER_GROUP, (area, dept, L * T)
            seq = []
            for r in range(L):                                  # round-major: every template once per round,
                for j in range(T):                              # each on a different location (step 3)
                    seq.append(((r + 3 * j) % L, j))
            seen, slot = set(), 0
            for li, j in seq:
                if (li, j) in seen: continue
                seen.add((li, j)); slot += 1
                if slot > SLOTS_PER_GROUP: break
                name, short, ptype, volt = tpls[j]
                f = dict(loc=locs[li], hv=HV[area])
                rows.append({"Operation_Area_Code": area, "Department_Code": dept, "Slot": slot,
                             "Project_Name": name.format(**f), "Project_Short_Name": short.format(**f), "Site_Location": locs[li],
                             "Project_Type": ptype, "Voltage_Level": volt.format(**f), "Entity_Source_Type": PROJECT_SOURCE_TYPE})
    return rows

def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="ascii") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\r\n"); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in header})

def build():
    cons = []
    for cid, name in CONSULTANTS:
        parts = name.split(" ")
        cons.append({"Consultant_ID": cid, "Consultant_Name": name, "Consultant_Display_Name": name,
                     "Consultant_Short_Name": f"{parts[0]} {parts[-1]}", "Consultant_Company": "",
                     "Entity_Source_Type": CONSULTANT_SOURCE_TYPE, "Identity_Verification_Status": "Not verified - illustrative name"})
    ctr = [{"Contractor_ID": i, "Contractor_Name": n, "Contractor_Display_Name": n + FICTIONAL, "Contractor_Short_Name": s + FICTIONAL,
            "Entity_Source_Type": CONTRACTOR_SOURCE_TYPE, "Fictional_Name": "Y",
            "Reference_Assignment": "None - no authoritative contractor assignment supplied"} for i, n, s in CONTRACTORS]
    smap = [{"Source_Contractor_Name": f"Demo Contractor {chr(65 + k)}", "Contractor_ID": CONTRACTORS[k][0]} for k in range(12)]
    deps = [{"Department_Code": c, "Department_Name": n, "Department_Short_Name": s, "Entity_Source_Type": LABEL_SOURCE_TYPE} for c, n, s in DEPARTMENTS]
    areas = [{"Operation_Area_Code": c, "Operation_Area_Name": n, "Operation_Area_Short_Name": s, "Entity_Source_Type": LABEL_SOURCE_TYPE} for c, n, s in AREAS]
    cat = catalogue()
    # ---------------- validation (refuse to write an inconsistent master)
    def uniq(xs, what):
        d = {x for x in xs if xs.count(x) > 1}
        assert not d, f"duplicate {what}: {d}"
    uniq([c["Consultant_ID"] for c in cons], "consultant id"); uniq([c["Consultant_Name"] for c in cons], "consultant name")
    uniq([c["Consultant_Short_Name"] for c in cons], "consultant short name")
    uniq([c["Contractor_ID"] for c in ctr], "contractor id"); uniq([c["Contractor_Display_Name"] for c in ctr], "contractor name")
    uniq([c["Contractor_Short_Name"] for c in ctr], "contractor short name")
    ref_names = {n.lower() for _, n in REFERENCE_COMPANIES}
    assert not any(c["Contractor_Name"].lower() in ref_names for c in ctr), "a fictional name equals a reference company"
    uniq([d["Department_Name"] for d in deps], "department label"); uniq([a["Operation_Area_Name"] for a in areas], "area name")
    names = [r["Project_Name"] for r in cat]; uniq(names, "project name"); uniq([r["Project_Short_Name"] + r["Operation_Area_Code"] + r["Department_Code"] + str(r["Slot"]) for r in cat], "slot")
    every = [c["Consultant_Name"] for c in cons] + [c["Contractor_Display_Name"] for c in ctr] + names + [d["Department_Name"] for d in deps]
    assert not [x for x in every if any(w in x.lower() for w in PLACEHOLDER_WORDS)], "placeholder word in a governed name"
    assert all(x.isascii() for x in every)
    assert max(len(n) for n in names) <= 60, max(names, key=len)
    for a, _, _ in AREAS:
        for d in TEMPLATES:
            assert sum(1 for r in cat if r["Operation_Area_Code"] == a and r["Department_Code"] == d) == SLOTS_PER_GROUP
    # ---------------- write
    write_csv(os.path.join(OUT, "consultants_master.csv"), list(cons[0]), cons)
    write_csv(os.path.join(OUT, "contractors_master.csv"), list(ctr[0]), ctr)
    write_csv(os.path.join(OUT, "contractor_source_map.csv"), ["Source_Contractor_Name", "Contractor_ID"], smap)
    write_csv(os.path.join(OUT, "departments_master.csv"), list(deps[0]), deps)
    write_csv(os.path.join(OUT, "operation_areas_master.csv"), list(areas[0]), areas)
    write_csv(os.path.join(OUT, "project_name_catalogue.csv"), list(cat[0]), cat)
    pm_header = ["Contract_No", "Project_Name", "Project_Short_Name", "Site_Location", "Project_Type", "Voltage_Level",
                 "Operation_Area_Code", "Department_Code", "Consultant_ID", "Contractor_ID", "Project_Status", "Entity_Source_Type"]
    pm_path = os.path.join(OUT, "projects_master.csv")
    if not os.path.exists(pm_path):                                    # never overwrite frozen bindings
        write_csv(pm_path, pm_header, [])
    write_csv(os.path.join(REF, "contractors_reference_list.csv"), ["Reference_ID", "Company_Name", "Assignment_Status", "Note"],
              [{"Reference_ID": i, "Company_Name": n, "Assignment_Status": "NOT ASSIGNED - reference only",
                "Note": "Real organisation. Must not be joined to synthetic performance data."} for i, n in REFERENCE_COMPANIES])
    # consolidated export (generated)
    flat = ([{"Entity_Type": "Consultant", "Entity_Key": c["Consultant_ID"], "Entity_Name": c["Consultant_Name"], "Display_Name": c["Consultant_Display_Name"],
              "Short_Name": c["Consultant_Short_Name"], "Entity_Source_Type": c["Entity_Source_Type"]} for c in cons] +
            [{"Entity_Type": "Contractor", "Entity_Key": c["Contractor_ID"], "Entity_Name": c["Contractor_Name"], "Display_Name": c["Contractor_Display_Name"],
              "Short_Name": c["Contractor_Short_Name"], "Entity_Source_Type": c["Entity_Source_Type"]} for c in ctr] +
            [{"Entity_Type": "Department", "Entity_Key": d["Department_Code"], "Entity_Name": d["Department_Name"], "Display_Name": d["Department_Name"],
              "Short_Name": d["Department_Short_Name"], "Entity_Source_Type": d["Entity_Source_Type"]} for d in deps] +
            [{"Entity_Type": "Operation Area", "Entity_Key": a["Operation_Area_Code"], "Entity_Name": a["Operation_Area_Name"], "Display_Name": a["Operation_Area_Name"],
              "Short_Name": a["Operation_Area_Short_Name"], "Entity_Source_Type": a["Entity_Source_Type"]} for a in areas] +
            [{"Entity_Type": "Project catalogue slot", "Entity_Key": f"{r['Operation_Area_Code']}|{r['Department_Code']}|{r['Slot']:03d}",
              "Entity_Name": r["Project_Name"], "Display_Name": r["Project_Name"], "Short_Name": r["Project_Short_Name"],
              "Operation_Area_Code": r["Operation_Area_Code"], "Department_Code": r["Department_Code"], "Site_Location": r["Site_Location"],
              "Project_Type": r["Project_Type"], "Voltage_Level": r["Voltage_Level"], "Entity_Source_Type": r["Entity_Source_Type"]} for r in cat])
    hdr = ["Entity_Type", "Entity_Key", "Entity_Name", "Display_Name", "Short_Name", "Operation_Area_Code", "Department_Code",
           "Site_Location", "Project_Type", "Voltage_Level", "Entity_Source_Type"]
    write_csv(os.path.join(OUT, "entity_master.csv"), hdr, flat)
    doc = {"name": "PDC HSSE Control Tower - governed entity master", "version": "V2.4.1",
           "generated_by": "tools/entity_master.py (edit the per-entity CSVs or this tool, never this export)",
           "provenance": {"consultants": CONSULTANT_SOURCE_TYPE, "contractors": CONTRACTOR_SOURCE_TYPE, "projects": PROJECT_SOURCE_TYPE,
                          "departments_and_areas": LABEL_SOURCE_TYPE,
                          "synthetic_data": "The KPI performance dataset is synthetic (Demo_Flag). Entity names are illustrative or fictional."},
           "consultants": cons, "contractors": ctr, "contractor_source_map": smap, "departments": deps, "operation_areas": areas,
           "project_name_catalogue": {"slots_per_group": SLOTS_PER_GROUP, "binding_rule":
                "Contracts without a row in projects_master.csv are ranked by Contract_No within Operation Area x Department and take the "
                "next free catalogue slot of that group; a department code missing from departments_master.csv uses group '*'.",
                "entries": cat}}
    json.dump(doc, open(os.path.join(OUT, "entity_master.json"), "w"), indent=1)
    return cons, ctr, smap, deps, areas, cat

def check(folder):
    """Release gate: validate the master files AS THEY ARE ON DISK (catches manual edits). Returns a list of issues."""
    def load(fn):
        with open(os.path.join(folder, fn), encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    issues, notes = [], []
    def need(ok, msg):
        if not ok: issues.append(msg)
    def dupes(xs): return sorted({x for x in xs if xs.count(x) > 1})
    def placeholder(x): return any(w in (x or "").lower() for w in PLACEHOLDER_WORDS)
    cons, ctr, smap = load("consultants_master.csv"), load("contractors_master.csv"), load("contractor_source_map.csv")
    deps, areas, cat, pm = load("departments_master.csv"), load("operation_areas_master.csv"), load("project_name_catalogue.csv"), load("projects_master.csv")
    # consultants: the owner-approved mapping is LOCKED
    need(sorted((r["Consultant_ID"], r["Consultant_Name"]) for r in cons) == sorted(CONSULTANTS),
         "consultants_master.csv differs from the locked owner-approved mapping (CNS-01..CNS-20)")
    need(not dupes([r["Consultant_Short_Name"] for r in cons]), f"duplicate consultant short names {dupes([r['Consultant_Short_Name'] for r in cons])}")
    need(all(not r["Consultant_Company"].strip() for r in cons), "Consultant_Company filled although no authoritative employer mapping was supplied")
    # contractors: fictional names only; the real-company reference list is never used
    ids = [r["Contractor_ID"] for r in ctr]
    need(not dupes(ids) and not dupes([r["Contractor_Display_Name"] for r in ctr]), "duplicate contractor id or display name")
    need(all(r["Fictional_Name"] == "Y" and r["Contractor_Display_Name"].endswith(FICTIONAL) for r in ctr), "a contractor display name is not marked (fictional)")
    need(all(r["Contractor_ID"] in ids for r in smap) and not dupes([r["Source_Contractor_Name"].upper() for r in smap]),
         "contractor_source_map.csv: unknown Contractor_ID or duplicate exported name")
    # departments / areas: approved labels, codes preserved
    need(sorted((r["Department_Code"], r["Department_Name"]) for r in deps) == sorted((c, n) for c, n, _ in DEPARTMENTS), "departments_master.csv differs from the approved labels")
    need(sorted((r["Operation_Area_Code"], r["Operation_Area_Name"]) for r in areas) == sorted((c, n) for c, n, _ in AREAS), "operation_areas_master.csv differs from the approved names")
    # catalogue + frozen bindings
    names = [r["Project_Name"] for r in cat]
    need(not dupes(names), f"duplicate catalogue project names {dupes(names)[:3]}")
    need(not dupes([(r["Operation_Area_Code"], r["Department_Code"], r["Slot"]) for r in cat]), "duplicate catalogue slot")
    need(all(r["Slot"].isdigit() for r in cat), "non-integer catalogue slot")
    groups = {}
    for r in cat: groups[(r["Operation_Area_Code"], r["Department_Code"])] = groups.get((r["Operation_Area_Code"], r["Department_Code"]), 0) + 1
    need(len(groups) == len(AREAS) * len(TEMPLATES) and all(n >= SLOTS_PER_GROUP for n in groups.values()),
         f"catalogue must hold >= {SLOTS_PER_GROUP} slots for each of {len(AREAS) * len(TEMPLATES)} Operation Area x Department groups")
    need(max((len(n) for n in names), default=0) <= 60, "catalogue project name longer than 60 characters")
    need(not dupes([r["Contract_No"] for r in pm]) and not dupes([r["Project_Name"] for r in pm]), "projects_master.csv: duplicate Contract_No or project name")
    # placeholder words and real-company names: never in any governed name
    governed = ([r["Consultant_Name"] for r in cons] + [r["Contractor_Display_Name"] for r in ctr] + names +
                [r["Department_Name"] for r in deps] + [r["Operation_Area_Name"] for r in areas] + [r["Project_Name"] for r in pm])
    need(not [x for x in governed if placeholder(x)], f"placeholder word in a governed name: {[x for x in governed if placeholder(x)][:3]}")
    ref = [n.lower() for _, n in REFERENCE_COMPANIES]
    for fn in ("consultants_master.csv", "contractors_master.csv", "contractor_source_map.csv", "project_name_catalogue.csv", "projects_master.csv",
               "departments_master.csv", "operation_areas_master.csv"):
        text = open(os.path.join(folder, fn), encoding="utf-8-sig").read().lower()
        hit = [n for n in ref if n in text]
        need(not hit, f"{fn} contains a real company from the reference list: {hit}")
    notes.append(f"{len(cons)} consultants (locked mapping), {len(ctr)} fictional contractors, {len(smap)} source-map rows, {len(deps)} departments, "
                 f"{len(areas)} areas, {len(cat)} catalogue slots in {len(groups)} groups, {len(pm)} frozen project bindings")
    return issues, notes

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--check":
        issues, notes = check(sys.argv[2])
        print("ENTITY MASTER CHECK", "PASS" if not issues else "FAIL", "-", "; ".join(notes))
        for i in issues: print("  FAIL", i)
        sys.exit(1 if issues else 0)
    cons, ctr, smap, deps, areas, cat = build()
    print(f"consultants={len(cons)} contractors={len(ctr)} source_map={len(smap)} departments={len(deps)} areas={len(areas)} "
          f"catalogue={len(cat)} ({len(cat) // SLOTS_PER_GROUP} groups x {SLOTS_PER_GROUP}); longest project name={max(len(r['Project_Name']) for r in cat)} chars")
    for r in cat[:3] + [r for r in cat if r["Operation_Area_Code"] == "EOA" and r["Department_Code"] == "REI"][:3] + [r for r in cat if r["Department_Code"] == "Thermal" and r["Operation_Area_Code"] == "WOA"][:2]:
        print("  ", r["Operation_Area_Code"], r["Department_Code"], r["Slot"], "|", r["Project_Name"], "|", r["Project_Short_Name"], "|", r["Voltage_Level"])
