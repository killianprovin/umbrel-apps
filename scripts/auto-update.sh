#!/bin/bash
# Optional host job. The app itself never gets access to the Umbrel API.
set -euo pipefail
app=provin-transmission
available=$(umbreld client apps.updates.query)
if jq -e --arg app "$app" 'any(.[]; .id == $app)' <<<"$available" >/dev/null; then
  exec umbreld client apps.update.mutate --appId "$app"
fi
