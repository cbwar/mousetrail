# Mousetrail

Une traînée lumineuse qui suit le curseur de la souris, pour Linux, avec une icône dans la zone de notification.

Mousetrail fonctionne dans une session **X11** avec compositeur, comme celle de Linux Mint Cinnamon. Wayland n'est pas
pris en charge.

## Installation

Téléchargez le fichier `.deb` depuis la page [Releases](https://github.com/cbwar/mousetrail/releases), puis :

```bash
sudo apt install ./mousetrail_*_all.deb
```

Le paquet est prévu pour Linux Mint 22 et Ubuntu 24.04. Il utilise le Python et le PyQt du système.

Pour le désinstaller : `sudo apt remove mousetrail`.

## Utilisation

Lancez **Mousetrail** depuis le menu des applications, ou la commande `mousetrail`. Le menu de l'icône (clic gauche ou droit) propose :

- **Enable** : affiche ou masque la traînée ;
- **Settings…** : règle la couleur, l'arc-en-ciel, la durée, la taille, le masquage
  en plein écran ou pendant un glisser et le lancement à l'ouverture de session ;
- **About…** : affiche la version, la licence, le lien du projet et les versions de Python et de Qt ;
- **Quit** : ferme l'application.

Les réglages sont enregistrés dans `~/.config/mousetrail/mousetrail.conf`. La case « Start at login »
crée ou supprime `~/.config/autostart/mousetrail.desktop`.

### Options de la ligne de commande

| Option | Effet | Valeur par défaut |
| --- | --- | --- |
| `--color` | Couleur, par nom ou par code (`red`, `"#ff8800"`) | `#00c8ff` |
| `--rainbow` | Couleurs changeantes | désactivé |
| `--duration` | Durée de la traînée, en secondes | `0.4` |
| `--size` | Épaisseur, en pixels | `10` |
| `--hide-fullscreen` | Masque la traînée quand la fenêtre active est en plein écran (jeux, vidéos) | désactivé |
| `--hide-dragging` / `--no-hide-dragging` | Masque la traînée tant que le bouton gauche est maintenu (fenêtres, texte, fichiers) | activé |

Une option donnée au lancement est prioritaire sur le réglage enregistré.

Une seule instance tourne à la fois : un second lancement s'arrête aussitôt sans toucher à la première.

## Développement

Le projet utilise [uv](https://docs.astral.sh/uv/).

```bash
uv run mousetrail          # lancer l'application
uv run ruff check          # vérifier le code
uv run ruff format         # formater le code
xvfb-run -a uv run pytest  # lancer les tests (paquet xvfb)
./build-deb.sh             # construire le .deb dans dist/
```

### Publier une version

1. Modifiez `version` dans `pyproject.toml`, lancez `uv lock` et committez.
2. Poussez le tag correspondant, par exemple `git tag v0.2.0 && git push origin v0.2.0`.

GitHub Actions vérifie le code, lance les tests, construit le `.deb` et l'attache à une nouvelle release. La
publication échoue si le tag ne correspond pas à la version.

## Licence

Mousetrail est distribué sous licence [GPL v3](LICENSE) ou toute version ultérieure.
