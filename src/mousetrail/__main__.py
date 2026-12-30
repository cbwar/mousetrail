"""Traînée de souris pour Linux (session X11 avec compositeur).

Usage : mousetrail [--couleur "#00c8ff"] [--arc-en-ciel]
                   [--duree 0.4] [--taille 10]
Arrêt : Ctrl+C
"""

import argparse
import fcntl
import os
import signal
import sys

from .configuration import valeurs_enregistrees
from .icone import Icone
from .qt import QtCore, QtGui, QtWidgets
from .trainee import Trainee


def verrouiller():
    """Prend le verrou d'instance unique, que le noyau libère à la mort du processus."""
    chemins = QtCore.QStandardPaths
    dossier = chemins.writableLocation(chemins.StandardLocation.RuntimeLocation)
    if not dossier:  # Qt refuse un dossier d'exécution qui n'est pas privé
        sys.exit("Aucun dossier d'exécution utilisable.")
    verrou = os.path.join(dossier, "mousetrail.lock")
    # Le descripteur reste ouvert : le fermer libérerait le verrou.
    descripteur = os.open(verrou, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(descripteur, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Mousetrail est déjà lancé.")


def main():
    ap = argparse.ArgumentParser(description="Traînée de souris pour Linux (X11)")
    ap.add_argument("--couleur", default="#00c8ff", help="nom ou code, ex. red, #ff8800")
    ap.add_argument("--arc-en-ciel", action="store_true", help="couleurs changeantes")
    ap.add_argument("--duree", type=float, default=0.4, help="durée en secondes")
    ap.add_argument("--taille", type=float, default=10, help="épaisseur en pixels")
    reglages = QtCore.QSettings("mousetrail", "mousetrail")
    ap.set_defaults(**valeurs_enregistrees(reglages))
    opts = ap.parse_args()
    if opts.duree <= 0 or opts.taille <= 0:
        ap.error("--duree et --taille doivent être supérieures à 0")
    if not QtGui.QColor(opts.couleur).isValid():
        ap.error(f"couleur inconnue : {opts.couleur}")

    verrouiller()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QtWidgets.QApplication(sys.argv[:1])
    fenetre = Trainee(opts)
    fenetre.show()
    app.setQuitOnLastWindowClosed(False)
    icone = Icone(fenetre, reglages)
    icone.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
