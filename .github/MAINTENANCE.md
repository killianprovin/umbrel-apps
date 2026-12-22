[Provin](../) / Maintenance

# Publier une version

Le [workflow Store](https://github.com/killianprovin/umbrel-apps/actions/workflows/store.yml) vérifie les sources tous les jours à 03 h 19 UTC. Pour lancer le même contrôle à la demande, utilise **Run workflow**. Seules les exécutions planifiées ou manuelles sur `main` peuvent publier.

| Paquet | Images suivies |
| --- | --- |
| LAPSE | Dernière [version stable](https://github.com/Schwponaco-org/lapse/releases) et index multiarchitecture du registre GHCR |
| Transmission Tailscale | Images de [Transmission](https://github.com/getumbrel/umbrel-apps/blob/master/transmission/docker-compose.yml) et [Tailscale](https://github.com/getumbrel/umbrel-apps/blob/master/tailscale/docker-compose.yml) fixées par Umbrel |

Le paquet reprend la version de son application principale. Une mise à jour de Tailscale seule ou une nouvelle empreinte validée par Umbrel incrémente le suffixe `-patch.N`. Pour un changement manuel de configuration, incrémente aussi la version et décris le changement dans `releaseNotes`. Garde ces deux champs sur une ligne chacun, entre guillemets.

Une version majeure, un retour en arrière, une republication du même tag LAPSE ou une image sans Linux amd64 et arm64 demandent une vérification manuelle. Si le contrôle échoue, consulte les journaux du workflow. Un second environnement reproduit le changement avant publication et compare son empreinte au diff testé. Le dépôt doit autoriser GitHub Actions à écrire sur `main`.

## Vérifier une modification

Depuis la racine du dépôt, sur Linux avec Python 3, Bash et jq, lance les contrôles locaux.

```bash
python3 -m unittest discover -s tests -v
bash tests/hooks.sh
```

Sur une machine de test avec Docker Compose, Buildx, TUN et sudo, vérifie aussi les sources et les conteneurs.

```bash
python3 scripts/update.py --dry-run
bash tests/lapse.sh
bash tests/docker.sh
```

Les tests démarrent LAPSE avec deux dossiers temporaires. Pour Transmission, ils vérifient le RPC, le filtrage avant et après perte du tunnel, puis le démarrage de Tailscale. Le tunnel et la réponse Mullvad sont simulés. Le test en ligne demande un compte.

## Isolation de Transmission

Seul le service `vpn` reçoit `NET_ADMIN` et le périphérique TUN. Le processus Transmission, sans capacité Linux, partage son espace réseau. Les règles limitent l’UID 1000 à la sortie IPv4 par `tailscale0` et aux réponses RPC établies sur le pont Docker. Elles bloquent son IPv6. Le client utilise Quad9 dans le tunnel.

La [politique Tailscale](https://tailscale.com/docs/features/tailscale-system-policies) fixe l’identifiant de sortie. Au démarrage, le client vérifie aussi la réponse HTTPS de Mullvad. Ensuite, le pare-feu contrôle l’interface de sortie. Protège les sauvegardes de `data/tailscale`, qui contiennent l’identité de l’appareil.

### Tester une coupure

Sur une installation vide, vérifie d’abord la [sortie active](../provin-transmission/). Lance ces commandes séparément. Si la politique refuse la coupure, le test est inconclusif.

```bash
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale down
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' --max-time 5 http://192.0.2.1/
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale up
```

La requête doit échouer et le compteur DROP de l’UID 1000 doit augmenter. Vérifie à nouveau la sortie après rétablissement du tunnel. En cas de doute, arrête l’app.
