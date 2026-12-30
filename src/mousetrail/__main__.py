"""Traînée de souris pour Linux (session X11 avec compositeur).

Usage : mousetrail [--couleur "#00c8ff"] [--arc-en-ciel]
                   [--duree 0.4] [--taille 10]
Arrêt : Ctrl+C
"""

import argparse
import signal
import sys

from .configuration import valeurs_enregistrees
from .icone import Icone
from .qt import QtCore, QtGui, QtWidgets
from .trainee import Trainee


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
