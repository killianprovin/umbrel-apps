[Provin](../) / Transmission Tailscale

# Transmission Tailscale

Transmission utilise une sortie VPN Mullvad via Tailscale. Les autres applications gardent leur connexion habituelle.

<img src="guide.svg" width="600" alt="Transmission passe par Mullvad. En cas de coupure du tunnel, les transferts sont bloqués.">

## Première connexion

L’installation nécessite une place disponible dans [l’option Mullvad de Tailscale](https://tailscale.com/docs/features/exit-nodes/mullvad-exit-nodes). Transmission dispose de sa propre identité Tailscale et fonctionne indépendamment de l’app Tailscale d’Umbrel.

1. À l’installation, sélectionner le dossier de téléchargements et laisser le champ `MULLVAD_EXIT_ID` vide. L’interface de Transmission sera disponible une fois la connexion établie.
2. Dans **Réglages → Terminal → Transmission Tailscale**, lancer la commande suivante et ouvrir le lien de connexion affiché.

   ```sh
   tailscale up --hostname=transmission-vpn --accept-routes=false --accept-dns=false --shields-up
   ```

3. Dans [Tailscale → Mullvad](https://console.tailscale.com/admin/settings/general/mullvad), attribuer une place au nouvel appareil. Les sorties disponibles apparaissent dans le terminal de l’application avec cette commande.

   ```sh
   tailscale exit-node list
   ```

4. Choisir une sortie dont le nom se termine par `.mullvad.ts.net`. Dans la commande suivante, remplacer `IP` par son adresse dans la première colonne.

   ```sh
   tailscale whois IP
   ```

5. Reporter la valeur **Machine → ID** dans le champ `MULLVAD_EXIT_ID` des réglages avancés de l’app dans Umbrel. Appliquer et redémarrer l’application.

La connexion à Transmission se fait avec le compte `transmission` et le mot de passe affiché par Umbrel. L’identité Tailscale est conservée lors des mises à jour.

## Intégration facultative

Sonarr, Radarr et Cleanuparr peuvent se connecter à Transmission sur le réseau interne d’Umbrel.

| Réglage | Valeur |
| --- | --- |
| Hôte | `provin-transmission_vpn_1` |
| Port RPC | `9091` (HTTP) |
| Compte | `transmission` et mot de passe de l’app |
| Dossier | `/downloads`, associé au même dossier physique dans chaque application |

Le port `9098` sert à l’interface Umbrel. La file d’un autre client n’est pas importée automatiquement. Avant de réutiliser son dossier, une sauvegarde et l’arrêt de l’ancien client évitent les écritures concurrentes.

[Vérification de la connexion](../.github/MAINTENANCE.md#vérifier-la-sortie) · [Projet Transmission](https://transmissionbt.com/)
