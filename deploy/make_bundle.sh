#!/usr/bin/env bash
# Run on the Mac, from anywhere:   bash deploy/make_bundle.sh
# Packs only what the dashboard needs at runtime into deploy/dist/walmart_store_app.tar.gz (about 20 MB).
# Not included: app/.env (your API key; setup_vm.sh asks for it), the Kaggle train.csv, the 68 source reports and the
# full Chroma index (the app searches the section index in vectorstore/variants/), notebooks, decks and archives.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/deploy/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUT" "$STAGE/walmart_store_app"
B="$STAGE/walmart_store_app"

cd "$ROOT"
FILES=(
  app/dashboard.py
  app/.streamlit/config.toml
  app/assets/walmart_spark.svg
  app/data/agent_outputs_v3_v4.json
  app/data/agent_outputs_v3_v4_live.json
  app/data/triage_v3_cases_v4.csv
  app/data/triage_v3_depts_v4.csv
  app/data/dept_mapping.csv
  app/data/store_mapping.csv
  app/data/fiscal_calendar.csv
  app/data/features.csv
  app/data/ml_v33_complete/per_store_mad_experiment/per_store_mad_department_flags.csv
  app/vectorstore/variants/section_chunks.json
  app/vectorstore/variants/section_emb.npy
  app/vectorstore/variants/section_stats.json
)
for f in "${FILES[@]}"; do
  [ -f "$f" ] || { echo "missing: $f" >&2; exit 1; }
done
# shellcheck disable=SC2046
tar -cf - "${FILES[@]}" app/agents/*.py app/data/cases_v4 | tar -xf - -C "$B"
cp deploy/Dockerfile deploy/requirements.txt deploy/setup_vm.sh deploy/DEPLOY.md "$B/"
printf '__pycache__/\n*.pyc\n.env\n' > "$B/.dockerignore"

tar -czf "$OUT/walmart_store_app.tar.gz" -C "$STAGE" walmart_store_app
echo "Bundle: $OUT/walmart_store_app.tar.gz ($(du -h "$OUT/walmart_store_app.tar.gz" | cut -f1))"
echo "Next:   scp \"$OUT/walmart_store_app.tar.gz\" <user>@<vm-public-ip>:~/   (see deploy/DEPLOY.md)"
