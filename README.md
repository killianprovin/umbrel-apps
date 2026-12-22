# Provin pour Umbrel

Deux applications indépendantes pour une médiathèque sur umbrelOS.

| | Application | Usage |
| --- | --- | --- |
| <img src="provin-lapse/icon.svg" width="42" alt=""> | [**LAPSE**](provin-lapse/) | Recaler les sous-titres existants et les nouveaux arrivants. |
| <img src="provin-transmission/icon.svg" width="42" alt=""> | [**Transmission Tailscale**](provin-transmission/) | Réserver une sortie Mullvad à Transmission en gardant les autres apps sur leur connexion habituelle. |

## Ajouter le store

Dans **App Store → ⋯ → Stores communautaires**, ajoute cette adresse.

```text
https://github.com/killianprovin/umbrel-apps
```

Ouvre **Provin** et installe l’application de ton choix. [LAPSE](provin-lapse/) démarre dès l’installation. [Transmission Tailscale](provin-transmission/) demande une activation initiale avec l’option Mullvad de Tailscale.

## Mises à jour

[GitHub Actions](https://github.com/killianprovin/umbrel-apps/actions/workflows/store.yml) vérifie les versions chaque jour et publie les mises à jour compatibles après les tests. Les images sont fixées par empreinte SHA-256.

Dans Umbrel, ouvre **App Store → Mises à jour** pour choisir quand redémarrer l’application. Aucun script à installer sur le serveur.

[Signaler un problème](https://github.com/killianprovin/umbrel-apps/issues) · [Maintenance du store](.github/MAINTENANCE.md)
