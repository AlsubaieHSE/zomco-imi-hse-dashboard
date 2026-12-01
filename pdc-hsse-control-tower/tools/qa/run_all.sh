#!/usr/bin/env bash
# Re-runs every STATIC check of the PBIP and writes machine-readable results to docs/qa/.
# Usage: tools/qa/run_all.sh <baseline_pbip_folder> [schema_cache_dir]
# Requires: python3 with jsonschema + referencing; network access to developer.microsoft.com on first run.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
BASE="${1:?baseline folder}"; CACHE="${2:-$ROOT/.schema-cache}"; OUT="$ROOT/docs/qa"
mkdir -p "$CACHE" "$OUT"
python3 -I "$HERE/schema_validate.py"   "$BASE" "$CACHE" "$OUT/baseline_schema_validation.json"
python3 -I "$HERE/semantic_check.py"    "$BASE"          "$OUT/baseline_semantic_validation.json"
python3 -I "$HERE/schema_validate.py"   "$ROOT" "$CACHE" "$OUT/release_schema_validation.json"
python3 -I "$HERE/semantic_check.py"    "$ROOT"          "$OUT/release_semantic_validation.json"
python3 -I "$HERE/format_props_check.py" "$ROOT" "$BASE" | tee "$OUT/format_property_check.txt"
python3 -I "$HERE/regression_check.py"  "$BASE" "$ROOT"  "$OUT/regression_check.json" > /dev/null
python3 -I "$HERE/portability_check.py"  "$ROOT"          "$OUT/portability_check.json"
python3 -I "$HERE/layout_check.py"      "$ROOT"          "$OUT/layout_check.json"
python3 -I "$HERE/compose_report.py"    "$OUT"
