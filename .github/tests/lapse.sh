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
start() {
  dc up -d --force-recreate server
  for attempt in {1..30}; do
    if dc exec -T server python3 /app/healthcheck.py; then return; fi
    sleep 1
  done
  echo "LAPSE health check failed" >&2
  return 1
}

# Save an actual library preference, then recreate the container with the same data.
for interval in 21600 3600; do
  start
  dc exec -T --user 1000:1000 server python3 - "$interval" <<'PY'
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

api = "http://127.0.0.1:8080/api/"
with urlopen(api + "state", timeout=5) as response:
    state = json.load(response)
assert set(state["roots"]) == {"/downloads/shows", "/downloads/movies"}
assert state["interval"] == int(sys.argv[1]) and not state["paused"]
engine = state["engine"]
assert engine["strict"] and not engine["force"] and not engine["no_backup"]
assert Path("/data/lapse.db").is_file()
for root in state["roots"]:
    probe = Path(root) / ".write-test"
    probe.touch(exist_ok=False)
    probe.unlink()
if state["interval"] == 21600:
    request = Request(api + "interval", b'{"seconds":3600}', {"Content-Type": "application/json"})
    with urlopen(request, timeout=5) as response:
        assert response.status == 200
PY
done
test -f "$APP_DATA_DIR/data/lapse.db"
echo "LAPSE ready, writable libraries and persisted scan interval verified."
