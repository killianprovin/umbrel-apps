[Provin](../) / Maintenance

# Maintaining the store

The [Store workflow](https://github.com/killianprovin/umbrel-apps/actions/workflows/store.yml) checks for updates daily at 03:19 UTC. To check now, select **Run workflow** on `main`. Scheduled and manual runs on `main` can publish changes. Users install them from the Umbrel App Store.

| Package | Source |
| --- | --- |
| LAPSE | The latest stable [LAPSE release](https://github.com/Schwponaco-org/lapse/releases) and its GHCR image |
| Transmission Tailscale | The images pinned by Umbrel for [Transmission](https://github.com/getumbrel/umbrel-apps/blob/master/transmission/docker-compose.yml) and [Tailscale](https://github.com/getumbrel/umbrel-apps/blob/master/tailscale/docker-compose.yml) |

## Publish an update

Each package runs independently. The updater verifies the multi-platform digest and requires Linux amd64 and arm64 images. Major version changes, downgrades and republished LAPSE tags need manual review.

Pull requests and pushes to `main` test the pinned versions without polling upstream releases. Scheduled runs test changed packages. Manual runs test both. The arm64 runner applies the same diff as the amd64 runner.

A separate job reproduces each successful update, checks its diff against the tested digest and pushes the verified files together. One failed package leaves the run red but does not block the other. Shared test failures block both. The workflow needs permission to push to `main`.

- Keep `version` and `releaseNotes` on separate, double-quoted single lines.
- Use the main app version. Append or increment `-patch.N` for a Tailscale-only update, a reviewed image rebuild or a package change that existing installs need.
- Leave the version unchanged for store copy, gallery or README edits alone.
- Keep migration instructions in the app guide. The updater replaces the release notes on the next image change.

## Test a change

Run from the repository root with Python 3.9+, Bash and jq.

```bash
PYTHONPATH=.github python3 -m unittest discover -s .github/tests -v
bash .github/tests/hooks.sh
```

Check upstream without writing files. This needs network access and Docker Buildx. Omit `--app` to check both packages. A local GitHub token is optional.

```bash
python3 .github/update.py --dry-run --app lapse
python3 .github/update.py --dry-run --app transmission
```

Run the container tests only on a disposable Linux host with Docker Compose, TUN and sudo.

```bash
bash .github/tests/lapse.sh
bash .github/tests/transmission.sh
```

LAPSE checks both writable folders and a saved scan interval after container recreation. Transmission checks persistent mounts, RPC authentication and blocked direct connections before and after tunnel loss. The test simulates the tunnel and Mullvad response, then starts the real Tailscale daemon without signing in.

## Verify an Umbrel upgrade

1. On a test Umbrel, install the previous package. Use disposable folders and record the selected paths, settings and app version.
2. Apply the update through the App Store. Check that the selected folders and settings survived. Restart each app once.
3. For [LAPSE](../provin-lapse/), check a sample subtitle and restore its original from the library.
4. For [Transmission](../provin-transmission/), check the existing Tailscale identity, download queue and RPC credentials. Verify the exit before resuming transfers.

Only restore a Tailscale state backup to one device at a time. The `data/tailscale` folder contains the device identity. Keep it private and protect the separate downloads and media folders in your own backups.

## Check the VPN

Only the VPN container receives `NET_ADMIN` and TUN. Transmission shares its network namespace and runs as UID 1000 without Linux capabilities. The firewall blocks IPv6 for that user and restricts IPv4 to the tunnel and established RPC replies on the Docker bridge. DNS uses Quad9 through the tunnel.

The [Tailscale policy](https://tailscale.com/docs/features/tailscale-system-policies) selects the exit. In the **umbrelOS host terminal**, check that `ExitNodeStatus.ID` matches `MULLVAD_EXIT_ID`, `Online` is true and Mullvad confirms the connection.

```sh
sudo docker exec provin-transmission_vpn_1 tailscale status --json | jq .ExitNodeStatus
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 10 https://am.i.mullvad.net/connected
```

### Test tunnel loss

Use an empty test installation with a verified exit. Run each command separately. If policy prevents disconnecting, the test is inconclusive.

```sh
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale down
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 5 http://192.0.2.1/
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale up
```

The request must fail and the DROP counter for UID 1000 must increase. Verify the exit again after reconnecting. Stop the app if either check fails.
