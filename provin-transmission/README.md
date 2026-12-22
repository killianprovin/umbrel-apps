[Provin](../) / Transmission Tailscale

# Transmission Tailscale

Transmission dispose de son propre appareil Tailscale et d’une sortie Mullvad. Les autres applications gardent leurs routes habituelles. L’app Tailscale d’Umbrel est facultative.

## Première installation

Il faut une place disponible dans [l’option Mullvad de Tailscale](https://tailscale.com/docs/features/exit-nodes/mullvad-exit-nodes) et un accès au terminal Umbrel. Une installation déjà connectée conserve son identité lors d’une mise à jour.

1. Installe l’app. Choisis le dossier de téléchargements partagé avec Sonarr ou Radarr. Laisse `MULLVAD_EXIT_ID` vide. L’interface de Transmission sera disponible après activation.
2. Dans le terminal Umbrel, lance la commande suivante et ouvre le lien privé qu’elle affiche pour connecter le nouvel appareil.

```bash
sudo docker exec -it provin-transmission_vpn_1 tailscale up \
  --hostname=transmission-vpn --accept-routes=false --accept-dns=false --shields-up
```

3. Dans [Tailscale → Mullvad](https://console.tailscale.com/admin/settings/general/mullvad), attribue une place à ce nouvel appareil. Liste ensuite les sorties disponibles.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json |
  jq -r '.Peer[] | select(.ExitNodeOption and
    ((.DNSName // "") | rtrimstr(".") | endswith(".mullvad.ts.net")))
    | [.DNSName, .ID] | @tsv' | sort
```

4. Copie l’identifiant de la **deuxième colonne** dans `MULLVAD_EXIT_ID` dans les réglages avancés de l’app. Applique et redémarre l’app.
5. Ouvre Transmission dans Umbrel avec le compte `transmission` et le mot de passe affiché par Umbrel. Avant le premier téléchargement, vérifie que la sortie est en ligne et que Mullvad confirme la connexion.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json | jq .ExitNodeStatus
sudo docker exec provin-transmission_server_1 curl -4fsS --max-time 10 https://am.i.mullvad.net/connected
```

## Sonarr, Radarr et Cleanuparr

Si Umbrel demande un client, choisis **Transmission Tailscale**. Vérifie ensuite ces valeurs dans chaque application et teste la connexion.

| Réglage | Valeur |
| --- | --- |
| Hôte | `provin-transmission_vpn_1` |
| Port RPC | `9091`, HTTP sur le réseau Docker privé |
| Compte | `transmission` et mot de passe de l’app |
| Dossier | `/downloads`, associé au même dossier physique |

Le port `9098` sert à l’interface Umbrel. Aucune redirection de port sur le routeur n’est nécessaire.

**Migration depuis un autre client** — Sauvegarde son état et mets les transferts en pause. Arrête l’ancien client avant de réutiliser ses fichiers. La file n’est pas importée automatiquement. Désactive l’ancien client dans les applications connectées après validation.

## Si l’interface ne répond pas

Vérifie l’appareil, sa licence et l’identifiant de sortie avec les commandes de l’étape 5. Tant que Mullvad ne confirme pas la sortie, le client attend. Si le tunnel tombe, le pare-feu du conteneur bloque les connexions directes du client.

[Isolation et test de coupure](../.github/MAINTENANCE.md) · [Documentation de Transmission](https://transmissionbt.com/)
