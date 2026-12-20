#!/bin/bash
# Exercise both entrypoints and the optional update job without root or a network.
set -euo pipefail
base=$(pwd)
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cd "$dir"
mkdir config
export PATH="$dir:$PATH" RPC_PASSWORD='dummy' MULLVAD_EXIT_ID=nTEST

# Only these stand-ins may touch the firewall or start the daemons.
cat > mock <<'SH'
#!/bin/sh
echo "$(basename "$0") $*" >>calls
case "$(basename "$0")" in
  ip) echo '10.50.0.0/16 proto kernel scope link' ;;
  iptables-nft) exit "${FIREWALL_RC:-0}" ;;
  id) echo 1000 ;;
  curl) echo "${RESPONSE:-Disconnected}"; exit "${CURL_RC:-0}" ;;
  sleep) exit 42 ;;
  umbreld) echo "${UPDATES:-[]}" ;;
esac
SH
chmod +x mock
for name in ip iptables-nft ip6tables-nft chown id curl tailscaled transmission-daemon sleep umbreld; do
  ln -s mock "$name"
done
cp "$base/provin-transmission/hooks/resolv.conf" .
cp resolv.conf actual-dns
sed -e "s|/var/run/tailscale|$dir/run|g; s|/var/lib/tailscale|$dir/state|g; s|/config|$dir/config|g" \
  "$base/provin-transmission/hooks/vpn.sh" >vpn
sed -e "s|/sys/class/net/tailscale0|$dir/tun|g; s|/usr/bin/transmission-daemon|transmission-daemon|g" \
    -e "s|/opt/app/|$dir/|g; s|/etc/resolv.conf|$dir/actual-dns|g; s|/config/|$dir/config/|g" \
  "$base/provin-transmission/hooks/transmission.sh" >server

must_fail() { if "$@"; then echo "Unexpected success: $*" >&2; exit 1; fi; }
must_fail env FIREWALL_RC=1 sh vpn
must_fail env MULLVAD_EXIT_ID='a", "foo":"bad' sh vpn
must_fail grep -q '^tailscaled' calls
MULLVAD_EXIT_ID='' sh vpn
must_fail grep -q 'OUTPUT.*ACCEPT' calls
: >calls
sh vpn
jq -e '.ExitNodeID == "nTEST" and .UseTailscaleDNSSettings == "never"' run/policy.json >/dev/null
grep -q 'ip6tables-nft .*--uid-owner 1000 -j DROP' calls
grep -q 'iptables-nft .*--uid-owner 1000 -j DROP' calls
grep -q 'iptables-nft .*tailscale0 .*--uid-owner 1000 -j ACCEPT' calls
grep -q '^tailscaled .*--syspolicy-file=' calls

echo '{"download-dir":"/downloads/preserved"}' >config/settings.json
must_fail sh server
touch tun
must_fail sh server
export RESPONSE='You are connected to Mullvad (test).'
must_fail env CURL_RC=28 sh server
echo 'wrong' >actual-dns
must_fail sh server
must_fail grep -q '^transmission-daemon' calls
cp resolv.conf actual-dns
sh server
grep -q '^transmission-daemon' calls
jq -e '.["download-dir"] == "/downloads/preserved" and .["rpc-password"] == "dummy"
       and .["rpc-authentication-required"] and (.["port-forwarding-enabled"] | not)' \
  config/settings.json >/dev/null

UPDATES='[{"id":"other"}]' bash "$base/scripts/auto-update.sh"
must_fail grep -q 'apps.update.mutate' calls
UPDATES='[{"id":"provin-transmission"}]' bash "$base/scripts/auto-update.sh"
grep -qx 'umbreld client apps.update.mutate --appId provin-transmission' calls
echo "Entrypoint and update checks passed"
