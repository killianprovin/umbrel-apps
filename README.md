# Store Provin pour Umbrel

Ajoute `https://github.com/killianprovin/umbrel-apps` aux stores communautaires d’Umbrel. Les deux applications s’installent indépendamment.

## LAPSE en mode autonome

Bazarr télécharge les sous-titres. LAPSE recale les fichiers externes déjà présents et surveille les nouveaux arrivants. Il peut prendre une piste intégrée comme référence. Le contenu des vidéos reste inchangé.

1. **Avant de mettre à jour la version 2.6.0**, clique sur **Pause** dans LAPSE. Attends la fin des éventuelles synchronisations en cours dans Bazarr.
2. Dans **Bazarr → Settings → Subtitles → Processing → Audio Synchronization**, désactive **Enable Automatic Subtitles Audio Synchronization** et sauvegarde. Garde la recherche et le téléchargement actifs.
3. Dans Umbrel, mets à jour **LAPSE** sans le désinstaller. Vérifie que **Films** pointe sur `movies` et **Séries** sur `shows`. Ces deux dossiers passent en lecture et écriture. Pour une première installation, sélectionne ces deux sous-dossiers dès l’installation. Le scan démarre aussitôt si l’application est active.
4. Dans **LAPSE → Settings**, vérifie les dossiers `/downloads/shows` et `/downloads/movies`, **Overwrite, keep a backup** et **Write nothing rather than an unsure guess**. Laisse **Sync even when there is little to go on** décoché. Les choix enregistrés dans l’interface ont priorité sur les valeurs du store.
5. Si tu as mis LAPSE en pause, clique sur **Resume**, puis **Scan now**. Suis les résultats dans **Library**. **Scan now** tient compte du travail déjà fait. **Sync everything again** efface le suivi et reprend tout.

Par défaut, LAPSE vérifie aussi les dossiers toutes les six heures. Il ignore les petits décalages constants inférieurs à 80 ms. Les résultats incertains restent dans **Unsure** sans créer d’autre piste. Si le texte correspond à un autre épisode, remplace le sous-titre dans Bazarr.

Pour revenir en arrière, sélectionne la piste dans **Library → Undo selected**. Garde le fichier `.bak` adjacent pour pouvoir restaurer le premier original. LAPSE conserve le dernier résultat par paire vidéo/sous-titre dans sa base persistante. L’interface passe par l’authentification Umbrel.

[Documentation de LAPSE](https://github.com/Schwponaco-org/lapse/blob/v2.6.0/docs/docker.md). La version et l’empreinte de l’image restent fixées dans le store. Les mises à jour de LAPSE se publient manuellement dans le dépôt.

## Transmission Tailscale pour Umbrel

Une application communautaire pour isoler Transmission derrière un nœud de sortie Mullvad. Elle crée un deuxième appareil Tailscale sur le même serveur. Le choix du VPN de cet appareil reste indépendant de celui de l'hôte. Aucun changement de route sur l'hôte, aucune redirection de port sur la box.

**Cible** — umbrelOS 2.1.1 sur Linux, Docker avec TUN et nftables IPv4/IPv6. Il faut une place disponible dans l'[option Mullvad de Tailscale](https://tailscale.com/docs/features/exit-nodes/mullvad-exit-nodes). Le premier démarrage nécessite le terminal. Cette version doit encore être validée sur une installation Umbrel réelle.

## Installer

1. Dans l'App Store Umbrel, ouvre le menu des stores communautaires et ajoute `https://github.com/killianprovin/umbrel-apps`.
2. Installe **Transmission Tailscale** et choisis le même dossier de téléchargements que Sonarr et Radarr. Laisse `MULLVAD_EXIT_ID` vide pour l'instant. Tant que le VPN attend sa configuration, l'interface web ne répond pas.
3. Depuis le terminal du serveur, lance la commande suivante. Ouvre le lien de connexion dans ton navigateur et valide le nouvel appareil. Garde ce lien privé.

```bash
sudo docker exec -it provin-transmission_vpn_1 tailscale up \
  --hostname=transmission-vpn \
  --accept-routes=false --accept-dns=false --shields-up
```

4. Dans [Tailscale → Mullvad](https://console.tailscale.com/admin/settings/general/mullvad), ajoute le **nouvel appareil** et sauvegarde. Attends que les sorties soient disponibles puis liste leurs noms et identifiants.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json |
  jq -r '.Peer[] | select(.ExitNodeOption and
    ((.DNSName // "") | rtrimstr(".") | endswith(".mullvad.ts.net")))
    | [.DNSName, .ID] | @tsv' | sort
```

5. Copie la **deuxième colonne** de la sortie choisie dans les réglages avancés de l'app, variable `MULLVAD_EXIT_ID`. Applique le changement et redémarre l'app. Le champ attend l'identifiant stable du serveur Mullvad. Le nom DNS, l'adresse IP et les clés d'authentification ne conviennent pas.
6. Ouvre l'app dans Umbrel. Après l'authentification Umbrel, Transmission demande le compte `transmission` et le mot de passe généré par Umbrel, visible dans les informations de l'app. Il est réappliqué à chaque démarrage.

### Brancher les autres applications

| Réglage Sonarr / Radarr | Valeur |
| --- | --- |
| Client | Transmission |
| Hôte Docker | `provin-transmission_vpn_1` |
| Port RPC | `9091` |
| Utilisateur | `transmission` |
| Mot de passe | Celui de l'app dans Umbrel |
| SSL | Désactivé sur le réseau Docker privé |
| Chemin des fichiers | `/downloads`, avec le même dossier physique des deux côtés |

L'accès web passe par la passerelle Umbrel sur le port 9098. Ne publie ni ce port, ni 9091, ni 51413. Les autres applications, y compris les indexeurs, gardent la sortie réseau de l'hôte.

## Vérifier avant toute migration

Si l'hôte utilise déjà Mullvad, sélectionne une sortie différente pour le nouvel appareil. L'adresse publique seule ne suffit pas pour valider l'isolation.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale status --json |
  jq '{device: .Self.HostName, exit: .ExitNodeStatus}'
sudo docker exec provin-transmission_server_1 curl -4fsS --max-time 10 \
  https://am.i.mullvad.net/connected
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker logs --tail 15 provin-transmission_server_1
```

Vérifie l'identifiant choisi, la sortie en ligne et la réponse Mullvad. Pour tester une coupure, utilise l'app **vide**, avant d'ajouter un torrent. Exécute les commandes séparément dans le terminal du serveur.

```bash
sudo docker exec provin-transmission_vpn_1 tailscale down
sudo docker exec provin-transmission_server_1 curl -4fsS --noproxy '*' \
  --max-time 5 http://192.0.2.1/
sudo docker exec provin-transmission_vpn_1 iptables-nft -nvxL OUTPUT
sudo docker exec provin-transmission_vpn_1 tailscale up
```

Le test exige que la coupure réussisse, que la requête échoue et que le compteur DROP de l'UID 1000 augmente. Si la politique interdit la coupure, le test est inconclusif. Rétablis le tunnel, vérifie à nouveau la sortie et répète les vérifications après redémarrage. En cas de doute, arrête l'app.

**Migration depuis Transmission officiel.** Garde le client d'origine et sa protection réseau en place jusqu'à validation. Mets les files en pause et arrête l'ancien client avant de réutiliser les fichiers. Sauvegarde sa configuration et ses données de reprise. Le dossier de téléchargements peut être partagé, chaque application doit conserver son propre `/config`. La file existante n'est pas importée automatiquement. Teste le nouveau client dans Sonarr et Radarr avant de le sélectionner. Pour revenir en arrière, arrête le nouveau client, vérifie la protection du premier et reconnecte les applications au premier.

Si un ancien pare-feu global bloque les sorties des conteneurs hors VPN, il bloquera aussi le transport chiffré du nouveau client une fois le VPN global retiré. Planifie séparément sa désactivation avec un accès local de secours. L'installation ne touche jamais aux règles de l'hôte.

## Ce que protège le filtrage

- Le service `vpn` dispose de `NET_ADMIN` dans son propre espace réseau. Il installe les refus avant de créer `tailscale0`. Son état local persiste dans `data/tailscale`. Protège les sauvegardes de ce répertoire comme une clé d'appareil.
- Le service `server` partage cet espace, tourne sous l'UID 1000 et n'a aucune capacité Linux. Sa sortie IPv4 est limitée à `tailscale0`, hors plage Tailscale, et aux réponses RPC établies sur le pont Docker. L'IPv6 de cet UID est bloqué. Les connexions de pairs n'ont aucun port publié. La découverte locale et le mappage automatique de ports sont désactivés.
- Les requêtes DNS du client sont envoyées à Quad9 dans le tunnel, indépendamment du résolveur Docker de l'hôte. Le processus Tailscale lui-même doit pouvoir joindre son service de coordination et ses relais.
- La [politique Tailscale](https://tailscale.com/docs/features/tailscale-system-policies) impose la sortie choisie. Le contrôle HTTPS de Mullvad conditionne le démarrage du client. Ensuite, le pare-feu impose l'interface en continu. Il ne vérifie pas l'identité de l'opérateur à chaque paquet. Il faut faire confiance à l'hôte, au conteneur VPN et aux administrateurs du réseau Tailscale.

## Mises à jour

**Dépôt.** Le workflow GitHub Actions vérifie chaque jour les deux images du [store Umbrel officiel](https://github.com/getumbrel/umbrel-apps). Il recopie uniquement les versions et empreintes SHA-256, incrémente la version de l'app et publie sur `main` après validation. Les changements majeurs, les retours en arrière et les tags sans empreinte exigent une revue. Le workflow requiert l'autorisation d'écrire sur `main`. Sur un dépôt public inactif, vérifie que les exécutions planifiées restent activées.

**Serveur.** Par défaut, applique la mise à jour proposée dans Umbrel. Pour automatiser aussi l'installation de cette seule app, tu peux activer le minuteur ci-dessous après tes tests. Toute nouvelle version disponible pourra alors redémarrer l'app sans confirmation. Le client interne `umbreld` peut changer entre versions de l'OS.

Après avoir relu `scripts/auto-update.sh`, copie-le depuis un clone local du dépôt sur le serveur et lance ces commandes depuis la racine du clone.

```bash
sudo install -d /home/umbrel/umbrel/custom-hooks
sudo install -m 0700 scripts/auto-update.sh /home/umbrel/umbrel/custom-hooks/provin-update
sudo umbreld client apps.updates.query
```

Si la dernière commande renvoie un tableau JSON, ajoute ce bloc au fichier exécutable `/home/umbrel/umbrel/custom-hooks/pre-start`, avant sa sortie normale. Conserve les autres commandes déjà présentes. Pour un nouveau fichier, commence par `#!/bin/bash` et donne-lui les droits 0700. La commande peut aussi être lancée directement en root pour ce démarrage.

```bash
systemd-run --quiet --unit=provin-transmission-update \
  --on-calendar='*-*-* 05:10:00' \
  /home/umbrel/umbrel/custom-hooks/provin-update ||
  logger -t provin-update "Vérifier le minuteur de mise à jour"
```

Le minuteur s'exécute à 05 h 10, heure du serveur. Vérifie-le avec `systemctl list-timers provin-transmission-update.timer`. Pour le désactiver, enlève ce bloc et exécute `sudo systemctl stop provin-transmission-update.timer`. L'app ne monte jamais le socket Docker et ne possède aucun accès administrateur à Umbrel.

## Tests

```bash
python3 -m unittest discover -s tests -v
bash tests/hooks.sh
# Sur un hôte Linux de test avec Docker Compose, TUN et sudo
bash tests/docker.sh
```

Les deux premiers contrôles utilisent des données locales et des commandes simulées. Le dernier utilise les images réelles et un pont Docker isolé pour vérifier les refus réseau et l'authentification RPC. Il simule le tunnel et la réponse du service Mullvad. La validation en ligne se fait sur Umbrel avec ton propre compte.
