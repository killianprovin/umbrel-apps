[Provin](../) / Transmission Tailscale

# Transmission Tailscale

Transmission uses a dedicated Mullvad exit node. Other apps keep their usual network route.

**Before you install**

You need an available device slot on the [Tailscale Mullvad add-on](https://tailscale.com/docs/features/exit-nodes/mullvad-exit-nodes) and access to the Umbrel app terminal. This package has its own Tailscale identity and runs independently of the Umbrel Tailscale app.

The web interface stays unavailable until Transmission verifies the Mullvad connection. Complete the steps below in Umbrel first.

## Connect to Mullvad

1. Choose a writable **Downloads** folder. Leave `MULLVAD_EXIT_ID` blank. If another client uses that folder, back it up and stop the old client first. Its queue is not imported.
2. Open **Settings → App settings → Transmission Tailscale → Advanced → Open terminal**. Run this command in the VPN container and open the sign-in link it prints.

   ```sh
   tailscale up --hostname=transmission-vpn --accept-routes=false --accept-dns=false --shields-up
   ```

3. Assign a [Mullvad slot](https://console.tailscale.com/admin/settings/general/mullvad) to `transmission-vpn`. List the available exits in the same terminal.

   ```sh
   tailscale exit-node list
   ```

4. Choose a hostname ending in `.mullvad.ts.net`. Replace `IP` below with the address from the first column.

   ```sh
   tailscale whois IP
   ```

5. Copy **Machine → ID**. In the app's **Advanced → Environment variables**, set `MULLVAD_EXIT_ID` to that value. Apply the change and restart the app. The IP address and user ID will not work.

If the machine ID is missing, run this in the **umbrelOS host terminal**. The second column lists the IDs.

```sh
sudo docker exec provin-transmission_vpn_1 tailscale status --json |
  jq -r '.Peer[] | select(.ExitNodeOption and
    ((.DNSName // "") | rtrimstr(".") | endswith(".mullvad.ts.net")))
    | [.DNSName, .ID] | @tsv' | sort
```

## Verify the connection

Open Transmission from Umbrel on port `9098` ([screenshot](./transfers.webp)). Sign in as `transmission` with the password shown by Umbrel. Before adding a torrent, run this in the **umbrelOS host terminal**.

```sh
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 10 https://am.i.mullvad.net/connected
```

Expect **You are connected to Mullvad**. If the check fails, verify the device slot, exit ID and VPN logs before continuing. Transmission checks Mullvad at startup. Firewall rules block direct transfers if the tunnel drops.

<img src="guide.svg" width="600" alt="Transmission connects through Tailscale to a Mullvad exit node. Other apps keep their usual route.">

## Connect a media manager

Configure Sonarr, Radarr or Cleanuparr manually. The default `transmission_server_1` hostname points to the standard Umbrel package. Check for an existing download client before adding this one.

| Setting | Value |
| --- | --- |
| Host | `provin-transmission_vpn_1` |
| RPC port | `9091` over HTTP on the internal Umbrel network |
| Username | `transmission` |
| Password | The app password shown by Umbrel |
| Path | `/downloads` mapped to the same physical folder in both apps |

Use the download client's **Test** button before saving. Keep the RPC port internal.

[Maintenance and recovery](../.github/MAINTENANCE.md) · [Transmission](https://transmissionbt.com/) · [Tailscale](https://tailscale.com/) · [Report a packaging issue](https://github.com/killianprovin/umbrel-apps/issues)
