#!/usr/bin/env bash
# Get data/raw/smard/ from the GitHub Release snapshot (ADR 0013) and verify it with the manifest.
# Run from the repository root: bash scripts/get_raw_data.sh
set -euo pipefail

URL="${SNAPSHOT_URL:-https://github.com/pirat-one/forecasting-energy/releases/download/data-smard-v1/smard_raw.tar.gz}"

if [ -f data/raw/smard/manifest.csv ]; then
  echo "data/raw/smard/manifest.csv exists: skip the download."
else
  # Download to a temporary file first: a failed download leaves no partial data.
  tmp="$(mktemp)"
  trap 'rm -f "$tmp"' EXIT
  curl -fsSL "$URL" -o "$tmp"
  mkdir -p data/raw
  tar -xzf "$tmp" -C data/raw
fi

uv run python -c "
from src.data.smard import check_manifest
bad = check_manifest()
print(f'Manifest check: {len(bad)} files with a wrong or missing checksum')
raise SystemExit(len(bad) > 0)
"
