#!/bin/bash
# Run only on a disposable Linux Docker host with TUN. No keys, peers or Internet.
set -euo pipefail
test -c /dev/net/tun || sudo modprobe tun
tmp=$(mktemp -d)
export APP_DATA_DIR=$tmp UMBREL_ROOT=$tmp APP_PASSWORD=test-password
cp -R provin-transmission/hooks "$tmp"
mkdir -p "$tmp/data/"{config,tailscale,storage/downloads}
sudo chown 1000:1000 "$tmp/data/storage/downloads"
chmod 755 "$tmp"
# Replace only the tunnel and its public IP checker. Exercise the real firewall,
# the real Transmission daemon and its RPC authentication on an internal bridge.
cat >"$tmp/tailscaled" <<'SH'
#!/bin/sh
set -eu
/usr/local/bin/tailscaled --help 2>&1 | grep -q syspolicy-file
ip tuntap add dev tailscale0 mode tun
ip link set tailscale0 up
exec sleep 180
SH
cat >"$tmp/curl" <<'SH'
#!/bin/sh
echo "You are connected to Mullvad (simulated)."
SH
chmod +x "$tmp/tailscaled" "$tmp/curl"
image=$(awk '/image: linuxserver\/transmission/ {print $2}' provin-transmission/docker-compose.yml)
cat >"$tmp/test.yml" <<YML
networks:
  default:
    internal: true
services:
  app_proxy:
    stop_grace_period: 2s
    image: $image
    entrypoint: [python3, -m, http.server, "8080"]
  vpn:
    restart: "no"
    stop_grace_period: 2s
    environment:
      MULLVAD_EXIT_ID: nTEST
      PATH: /test:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
    volumes:
      - $tmp/tailscaled:/test/tailscaled:ro
  server:
    environment:
      PATH: /test:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
    volumes:
      - $tmp/curl:/test/curl:ro
YML
dc() { docker compose -p "test-$$" -f provin-transmission/docker-compose.yml -f "$tmp/test.yml" "$@"; }
cleanup() {
  if [ "$?" != 0 ]; then dc logs --tail 60 || true; fi
  dc down --volumes || true
  sudo rm -rf "$tmp"
}
trap cleanup EXIT
dc config -q
ip_of() { docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$(dc ps -q "$1")"; }
rpc() { dc exec -T app_proxy curl -s --max-time 1 -o /dev/null -w '%{http_code}' "$@" "$target"; }
start() {
  dc up -d
  target="http://$(ip_of vpn):9091/transmission/rpc"
  probe="http://$(ip_of app_proxy):8080/"
  for attempt in {1..15}; do
    dc exec -T vpn true
    if [[ $(rpc) == 401 ]]; then break; fi
    sleep 1
  done
  [[ $(rpc) == 401 ]]
  [[ $(rpc -u "transmission:$APP_PASSWORD") == 409 ]]
  dc exec -T vpn wget -T 5 -q -O /dev/null "$probe"
  dc exec -T server /usr/bin/curl --version
}
drops() { dc exec -T vpn iptables-nft -nvxL OUTPUT | awk '$3 == "DROP" {n+=$1} END{print n+0}'; }
blocked() {
  local before
  before=$(drops)
  if dc exec -T server /usr/bin/curl -sS --max-time 2 "$probe"; then
    echo 'Unexpected direct egress' >&2
    exit 1
  fi
  [[ $(drops) -gt $before ]]
}
start
blocked

# Recreate both services with the same bind mounts, as on a package update.
dc exec -T server sh -ec 'test "$(id -u)" = 1000; touch /downloads/.test /config/.test'
dc exec -T vpn touch /var/lib/tailscale/.test
test -f "$tmp/data/storage/downloads/.test"
dc down
start
dc exec -T server sh -ec 'test -f /downloads/.test; test -f /config/.test'
dc exec -T vpn sh -c 'test -f /var/lib/tailscale/.test'
blocked
dc exec -T vpn ip tuntap del dev tailscale0 mode tun
blocked
[[ $(rpc -u "transmission:$APP_PASSWORD") == 409 ]]
echo "RPC usable, direct egress dropped before and after removing TUN."

# Exercise the real, logged-out daemon too. No route to the Internet is needed.
dc exec -T -d vpn /bin/sh -c 'PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin exec /bin/sh /opt/app/vpn.sh >/tmp/daemon.log 2>&1'
for attempt in {1..12}; do
  if dc exec -T vpn tailscale debug prefs >"$tmp/prefs" 2>/dev/null &&
     dc exec -T vpn ip link show tailscale0 >/dev/null 2>&1; then
    echo "Real Tailscale daemon created its TUN and accepts local queries."
    exit 0
  fi
  sleep 1
done
dc exec -T vpn tail -n 25 /tmp/daemon.log
exit 1
