#!/usr/bin/env bash
# Cetak output cell notebook ADF SynapseNotebook.
#
# Pakai: scripts/fetch_notebook_output.sh <pipeline-run-id>
#
# Output ADF activity memuat notebookSnapshotStudioUrl tapi tidak memuat isi
# cell. Isinya diambil dari Synapse "run notebook" API, yang butuh token
# audience https://dev.azuresynapse.net (bukan audience workspace itu sendiri).
set -euo pipefail

RUN_ID="${1:?usage: fetch_notebook_output.sh <pipeline-run-id>}"
WS="ws-projectcloud"
POOL="${2:-sparkpc}"
SUB="6a6d3716-66d0-4178-a69b-3f8b54e83365"
RG="rg-projectcloud"
FACTORY="adf-projectcloud"

TOKEN=$(az account get-access-token --resource https://management.azure.com/ --query accessToken -o tsv)

SNAPSHOT=$(az datafactory activity-run query-by-pipeline-run \
  --factory-name "$FACTORY" --resource-group "$RG" --subscription "$SUB" \
  --run-id "$RUN_ID" \
  --last-updated-after "2020-01-01T00:00:00Z" --last-updated-before "2030-01-01T00:00:00Z" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
for a in d.get('value', []):
    out = a.get('output') or {}
    res = ((out.get('status') or {}).get('Output') or {}).get('result') or {}
    print(res.get('notebookSnapshotUrl', ''))
")

if [ -z "$SNAPSHOT" ]; then
  echo 'notebookSnapshotUrl tidak ditemukan (run belum Succeeded?)' >&2
  exit 1
fi

SYN_TOKEN=$(az account get-access-token --resource https://dev.azuresynapse.net --query accessToken -o tsv)
curl -s "$SNAPSHOT" -H "Authorization: Bearer $SYN_TOKEN" \
| python3 -c "
import json, sys
d = json.load(sys.stdin)
nb = (d.get('result') or {}).get('snapshot', {}).get('notebookContent') or {}
for cell in nb.get('cells', []):
    for out in cell.get('outputs', []) or []:
        text = out.get('text') or (out.get('data') or {}).get('text/plain') or ''
        if isinstance(text, list):
            text = ''.join(text)
        if text:
            print(text)
"
