"""PDC HSSE Consultant Reporting Package V3.0 - deterministic consultant workbook generator.

Governed entity master -> consultant Excel workbooks -> submission and evidence registers ->
consolidated Data_Export.csv (the existing Power Query ingestion contract) -> Power BI.

Nothing in this package invents performance values, contract numbers, consultant assignments,
submission dates or evidence. Missing inputs stay missing.
"""
VERSION = "3.0.0"
SCHEMA_VERSION = "PDC-CRW-3.0"          # consultant reporting workbook layout version
PACKAGE_NAME = "PDC Consultant Reporting Package"
