[Provin](../) / LAPSE

# LAPSE

LAPSE recale les sous-titres externes en s’appuyant sur une piste intégrée ou sur les voix. Il fonctionne seul. Si tu utilises Bazarr, laisse-lui la recherche et le téléchargement.

## Installation

1. Si Bazarr synchronise déjà les sous-titres, désactive la synchronisation automatique dans **Settings → Subtitles → Processing → Audio Synchronization**.
2. Dans Umbrel, sélectionne les deux dossiers qui contiennent tes films et tes séries. Ils peuvent porter n’importe quel nom. LAPSE a besoin d’y écrire pour corriger les sous-titres.
3. Ouvre **Library**. Le premier scan démarre automatiquement. Sur un disque mécanique, évite de lancer en même temps la génération de vignettes de Jellyfin.

Exemple pour deux langues dans un même dossier.

```text
Film (2024).mkv
Film (2024).fr.srt
Film (2024).en.srt
```

## Au quotidien

LAPSE surveille les nouveaux fichiers et revérifie les dossiers toutes les six heures. Il ignore les petits décalages constants sous 80 ms. Tes choix dans **Settings** restent prioritaires.

| Dans Library | Que faire |
| --- | --- |
| **Synced** | La piste a été corrigée ou était déjà calée. |
| **Unsure** | L’original est conservé. Vérifie le titre, la durée et le montage avant de remplacer la piste. |
| **Undo selected** | Restaure l’original à partir du fichier `.bak` adjacent. |
| **Sync selected again** | Réessaie uniquement les pistes sélectionnées, par exemple après une mise à jour du moteur. |

**Scan now** recherche les changements. **Sync everything again** relance toute la bibliothèque. L’historique est conservé dans les données de l’app. Les originaux restent avec les médias.

[Documentation du projet](https://github.com/Schwponaco-org/lapse/blob/main/docs/docker.md) · [Versions](https://github.com/Schwponaco-org/lapse/releases)
