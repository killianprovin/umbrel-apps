[Provin](../) / LAPSE

# LAPSE

LAPSE synchronise les sous-titres externes avec les dialogues d’un film ou d’un épisode. Il utilise une piste intégrée à la vidéo ou analyse la bande-son.

<img src="guide.svg" width="600" alt="Exemple de décalage de 800 millisecondes avant et après correction.">

## Installation

Le choix des dossiers **Films** et **Séries** se fait dans Umbrel. LAPSE a besoin d’un accès en écriture pour corriger les sous-titres et conserver les originaux. Les fichiers d’une même vidéo partagent le même nom de base.

```text
Film (2024).mkv
Film (2024).fr.srt
Film (2024).en.srt
```

**Avec Bazarr** · Bazarr peut continuer à télécharger les sous-titres. Pour éviter deux corrections successives, la synchronisation automatique de Bazarr doit être désactivée avant l’installation de LAPSE, dans **Settings → Subtitles → Processing → Audio Synchronization**.

## Bibliothèque

L’analyse démarre à l’installation. LAPSE surveille ensuite les nouveaux fichiers et vérifie les dossiers toutes les six heures. La première analyse peut solliciter le disque pendant plusieurs heures.

| Dans Library | Fonction |
| --- | --- |
| **Synced** | Sous-titre corrigé ou déjà synchronisé. |
| **Unsure** | Résultat incertain. Le fichier reste intact. |
| **Undo selected** | Restauration de l’original à partir du fichier `.bak` situé à côté du sous-titre. |
| **Scan now** | Recherche des changements dans les dossiers. |
| **Sync selected again** | Nouvelle analyse de la sélection. |

Les réglages enregistrés dans **Settings** sont prioritaires. Par défaut, LAPSE ignore les décalages constants inférieurs à 80 ms.

[Documentation](https://github.com/Schwponaco-org/lapse/blob/main/docs/docker.md) · [Versions](https://github.com/Schwponaco-org/lapse/releases)
