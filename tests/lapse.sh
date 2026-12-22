#!/bin/bash
# Real image, empty disposable library, no access to the host network.
set -euo pipefail
tmp=$(mktemp -d)
export APP_DATA_DIR=$tmp/state UMBREL_ROOT=$tmp
mkdir -p "$tmp/data/storage/downloads/"{movies,shows}
# Simulate Umbrel's separate data disk and two writable media folders.
mkdir -p "$APP_DATA_DIR/data"
sudo chown 1000:1000 "$tmp/data/storage/downloads/"{movies,shows}
cat >"$tmp/test.yml" <<'YML'
services:
  app_proxy:
    image: unused
  server:
    network_mode: none
    restart: "no"
YML

dc() { docker compose -p "lapse-$$" -f provin-lapse/docker-compose.yml -f "$tmp/test.yml" "$@"; }
cleanup() {
  if [ "$?" != 0 ]; then dc logs --tail 60 || true; fi
  dc down --volumes || true
  sudo rm -rf "$tmp"
}
trap cleanup EXIT
dc config -q
dc up -d server
for attempt in {1..30}; do
  if dc exec -T server python3 /app/healthcheck.py 2>/dev/null; then break; fi
  sleep 1
done

dc exec -T --user 1000:1000 server python3 - <<'PY'
import json
import os
from pathlib import Path
from urllib.request import urlopen

with urlopen("http://127.0.0.1:8080/api/state", timeout=5) as response:
    state = json.load(response)
assert set(state["roots"]) == {"/downloads/shows", "/downloads/movies"}
assert state["interval"] == 21600 and not state["paused"]
engine = state["engine"]
assert engine["strict"] and not engine["force"] and not engine["no_backup"]
assert Path("/data/lapse.db").is_file()
for root in state["roots"]:
    assert os.access(root, os.W_OK)
print("LAPSE ready, strict mode and backups enabled")
PY
test -f "$APP_DATA_DIR/data/lapse.db"
