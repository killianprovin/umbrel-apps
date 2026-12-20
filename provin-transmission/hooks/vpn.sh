#!/bin/sh
# Runs only in the VPN container. Nothing below changes the host namespace.
set -eu
umask 077
chown 1000:1000 /config
mkdir -p /var/run/tailscale /var/lib/tailscale
exit_id=${MULLVAD_EXIT_ID:-}
case "$exit_id" in
  *[!a-zA-Z0-9_-]*) echo "Invalid Mullvad node ID" >&2; exit 1 ;;
esac

# Install the deny rules before creating the TUN. Never flush a live chain.
# A reused namespace may still have the old Transmission process.
ip6tables-nft -I OUTPUT 1 -m owner --uid-owner 1000 -j DROP
iptables-nft  -I OUTPUT 1 -m owner --uid-owner 1000 -j DROP

# Only the Umbrel bridge can reach RPC. The broad LAN route in the
# Tailscale policy is needed for replies, never for new LAN connections.
subnet=$(ip -4 route show dev eth0 scope link | awk '$1 ~ /\// {print $1; exit}')
test -n "$subnet"
iptables-nft -I INPUT 1 -p tcp --dport 9091 -j DROP
iptables-nft -I INPUT 1 -i eth0 -s "$subnet" -p tcp --dport 9091 -j ACCEPT
policy=/var/run/tailscale/policy.json
if [ -n "$exit_id" ]; then
  printf '{"ExitNodeID":"%s","ExitNodeAllowLANAccess":"always","UseTailscaleDNSSettings":"never","UseTailscaleSubnets":"never","AllowIncomingConnections":"never"}\n' "$exit_id" > "$policy"
  iptables-nft -I OUTPUT 1 -o eth0 -d "$subnet" -p tcp --sport 9091 \
    -m owner --uid-owner 1000 -m conntrack --ctdir REPLY --ctstate ESTABLISHED -j ACCEPT
  iptables-nft -I OUTPUT 1 -o tailscale0 ! -d 100.64.0.0/10 -m owner --uid-owner 1000 -j ACCEPT
else
  echo "Enrollment only. Set MULLVAD_EXIT_ID in the Umbrel app settings."
  echo '{}' > "$policy"
fi

export TS_DEBUG_FIREWALL_MODE=nftables
exec tailscaled --tun=tailscale0 --syspolicy-file="$policy" \
  --state=/var/lib/tailscale/tailscaled.state --socket=/var/run/tailscale/tailscaled.sock
