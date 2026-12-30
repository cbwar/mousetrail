"""Lancement à l'ouverture de session (autostart XDG)."""

import os
import sys
from pathlib import Path

from .qt import QtCore


def fichier_demarrage():
    chemins = QtCore.QStandardPaths
    config = chemins.writableLocation(chemins.StandardLocation.GenericConfigLocation)
    return Path(config, "autostart", "mousetrail.desktop")


def demarrage_actif():
    try:
        lignes = fichier_demarrage().read_text(errors="replace").splitlines()
    except OSError:
        return False
    # Une entrée peut être désactivée sans être supprimée, comme le fait Cinnamon.
    return not {"X-GNOME-Autostart-enabled=false", "Hidden=true"} & set(lignes)


def citer(argument):
    """Argument d'une ligne Exec, selon la spécification Desktop Entry."""
    for caractere in '\\"`$':  # la barre oblique inverse en premier
        argument = argument.replace(caractere, "\\" + caractere)
    # Les barres obliques inverses sont doublées une seconde fois (valeur de type chaîne).
    return '"' + argument.replace("\\", "\\\\").replace("%", "%%") + '"'


def contenu():
    """Entrée de menu du paquet, avec la commande utilisée pour ce lancement."""
    texte = Path(__file__).with_name("mousetrail.desktop").read_text()
    programme = os.path.abspath(sys.argv[0])
    if os.path.realpath(programme) == "/usr/bin/mousetrail":
        return texte
    if programme.endswith("__main__.py"):  # python -m mousetrail
        commande = f"{citer(sys.executable)} -m mousetrail"
    else:
        commande = citer(programme)
    return texte.replace("Exec=mousetrail\n", f"Exec={commande}\n")


def activer_demarrage(actif):
    fichier = fichier_demarrage()
    try:
        if actif:
            fichier.parent.mkdir(parents=True, exist_ok=True)
            fichier.write_text(contenu())
        else:
            fichier.unlink(missing_ok=True)
    except OSError as erreur:
        print(f"Lancement à l'ouverture de session inchangé : {erreur}", file=sys.stderr)
