#!/bin/sh
# Run as the exact unprivileged user matched by the VPN firewall.
set -eu
[ "$(id -u)" = 1000 ]
: "${RPC_PASSWORD:?Missing RPC password}"
cmp -s /opt/app/resolv.conf /etc/resolv.conf || { echo "Unexpected DNS configuration" >&2; exit 1; }
trap 'exit 0' TERM INT
echo "Waiting for a verified Mullvad exit on tailscale0"
until [ -e /sys/class/net/tailscale0 ] && \
  result=$(curl -4fs --interface 'if!tailscale0' --noproxy '*' --max-time 8 \
    https://am.i.mullvad.net/connected) && \
  printf '%s\n' "$result" | grep -q '^You are connected to Mullvad '; do
  sleep 10 &
  wait "$!"
done

# Preserve torrents, resume data and the user's paths across upgrades.
umask 077
source=/config/settings.json
[ -f "$source" ] || source=/defaults/settings.json
jq -e '.["rpc-authentication-required"] = true |
       .["rpc-username"] = "transmission" |
       .["rpc-password"] = env.RPC_PASSWORD |
       .["rpc-whitelist-enabled"] = false |
       .["rpc-host-whitelist-enabled"] = false |
       .["rpc-bind-address"] = "0.0.0.0" |
       .["rpc-port"] = 9091 |
       .["rpc-enabled"] = true |
       .["port-forwarding-enabled"] = false |
       .["lpd-enabled"] = false |
       .["watch-dir-enabled"] = false' "$source" > /config/settings.json.tmp
mv /config/settings.json.tmp /config/settings.json
unset RPC_PASSWORD
umask 022
exec /usr/bin/transmission-daemon -f -g /config -M -C
