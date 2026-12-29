[Provin](../) / Maintenance

# Publier une version

Le [workflow Store](https://github.com/killianprovin/umbrel-apps/actions/workflows/store.yml) vérifie les sources tous les jours à 03 h 19 UTC. Le bouton **Run workflow** lance ce contrôle à la demande. Seules les exécutions planifiées ou manuelles sur `main` peuvent publier.

| Paquet | Images suivies |
| --- | --- |
| LAPSE | Dernière [version stable](https://github.com/Schwponaco-org/lapse/releases) et index multiarchitecture du registre GHCR |
| Transmission Tailscale | Images de [Transmission](https://github.com/getumbrel/umbrel-apps/blob/master/transmission/docker-compose.yml) et [Tailscale](https://github.com/getumbrel/umbrel-apps/blob/master/tailscale/docker-compose.yml) fixées par Umbrel |

Le paquet reprend la version de son application principale. Une mise à jour de Tailscale seule ou une nouvelle empreinte validée par Umbrel incrémente le suffixe `-patch.N`. Une modification manuelle du paquet nécessite une nouvelle `version` et une description dans `releaseNotes`. Les deux valeurs tiennent chacune sur une ligne entre guillemets.

Une version majeure, un retour en arrière, une republication du même tag LAPSE ou une image sans Linux amd64 et arm64 demandent une vérification manuelle. Avant publication, un second environnement reproduit le changement et compare son empreinte à celle des modifications testées. Le dépôt doit autoriser GitHub Actions à écrire sur `main`.

## Vérifier une modification

Les contrôles locaux s’exécutent à la racine du dépôt sous Linux, avec Python 3.9 ou plus récent, Bash et jq.

```bash
PYTHONPATH=.github python3 -m unittest discover -s .github/tests -v
bash .github/tests/hooks.sh
```

Les vérifications des sources et des conteneurs nécessitent Docker Compose, Buildx, TUN et sudo sur une machine de test.

```bash
python3 .github/update.py --dry-run
bash .github/tests/lapse.sh
bash .github/tests/transmission.sh
```

Les tests démarrent LAPSE avec deux dossiers temporaires. Pour Transmission, ils vérifient le RPC, le filtrage avant et après perte du tunnel, puis le démarrage de Tailscale. Le tunnel et la réponse Mullvad sont simulés. Le test en ligne demande un compte.

## Isolation de Transmission

Seul le service `vpn` reçoit `NET_ADMIN` et le périphérique TUN. Le processus Transmission, sans capacité Linux, partage son espace réseau. Les règles limitent l’UID 1000 à la sortie IPv4 par `tailscale0` et aux réponses RPC établies sur le pont Docker. Elles bloquent son IPv6. Le client utilise Quad9 dans le tunnel.

La [politique Tailscale](https://tailscale.com/docs/features/tailscale-system-policies) fixe l’identifiant de sortie. Au démarrage, le client vérifie aussi la réponse HTTPS de Mullvad. Ensuite, le pare-feu contrôle l’interface de sortie. Les sauvegardes de `data/tailscale` contiennent l’identité de l’appareil et doivent rester privées.

### Vérifier la sortie

Ces commandes se lancent dans le terminal **umbrelOS** de l’hôte. L’identifiant de la sortie doit correspondre à `MULLVAD_EXIT_ID`, avec `Online` à `true`. La réponse de Mullvad doit confirmer la connexion.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json | jq .ExitNodeStatus
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 10 https://am.i.mullvad.net/connected
```

Si `tailscale whois` ne renvoie aucun identifiant, la deuxième colonne de cette liste donne directement la valeur de `MULLVAD_EXIT_ID`.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json |
  jq -r '.Peer[] | select(.ExitNodeOption and
    ((.DNSName // "") | rtrimstr(".") | endswith(".mullvad.ts.net")))
    | [.DNSName, .ID] | @tsv' | sort
```

### Tester une coupure

Ce test est réservé à une installation vide dont la [sortie active](#vérifier-la-sortie) est confirmée. Chaque commande s’exécute séparément. Si la politique refuse la coupure, le résultat est inconclusif.

```bash
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale down
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 5 http://192.0.2.1/
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale up
```

La requête doit échouer et le compteur DROP de l’UID 1000 doit augmenter. Une nouvelle vérification de la sortie confirme le rétablissement du tunnel. En cas de doute, arrêter l’app.
