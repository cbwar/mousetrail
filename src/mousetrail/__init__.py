"""Traînée de souris pour Linux (session X11 avec compositeur).

Usage : mousetrail [--couleur "#00c8ff"] [--arc-en-ciel]
                   [--duree 0.4] [--taille 10]
Arrêt : Ctrl+C
"""

import argparse
import itertools
import os
import signal
import sys
import time
from collections import deque

if os.environ.get("XDG_SESSION_TYPE") == "wayland":
    sys.exit("Session Wayland détectée : ce script ne fonctionne que sous X11.")
os.environ["QT_QPA_PLATFORM"] = "xcb"

try:
    from PyQt6.QtCore import QPointF, QSettings, Qt, QTimer
    from PyQt6.QtGui import QColor, QCursor, QIcon, QPainter, QPen, QPixmap
    from PyQt6.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QMenu,
        QPushButton,
        QSystemTrayIcon,
        QWidget,
    )
except ImportError:
    from PyQt5.QtCore import QPointF, QSettings, Qt, QTimer
    from PyQt5.QtGui import QColor, QCursor, QIcon, QPainter, QPen, QPixmap
    from PyQt5.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QMenu,
        QPushButton,
        QSystemTrayIcon,
        QWidget,
    )


class Trainee(QWidget):
    def __init__(self, opts):
        super().__init__()
        self.opts = opts
        self.couleur = QColor(opts.couleur)
        self.points = deque()  # (x, y, instant)

        w = Qt.WindowType
        self.setWindowFlags(
            w.FramelessWindowHint
            | w.WindowStaysOnTopHint
            | w.Tool
            | w.X11BypassWindowManagerHint
            | w.WindowTransparentForInput
            | w.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        ecran = QApplication.primaryScreen()
        self.ajuster(ecran.virtualGeometry())
        ecran.virtualGeometryChanged.connect(self.ajuster)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.actualiser)
        self.timer.start(16)  # environ 60 images/s

    def ajuster(self, geometrie):
        self.setGeometry(geometrie)

    def actualiser(self):
        instant = time.monotonic()
        avait_des_points = bool(self.points)
        pos = QCursor.pos() - self.geometry().topLeft()
        x, y = pos.x(), pos.y()
        if not self.points or self.points[-1][:2] != (x, y):
            self.points.append((x, y, instant))
        # Le dernier point reste en mémoire : il sert de départ au mouvement suivant.
        while len(self.points) > 1 and instant - self.points[0][2] > self.opts.duree:
            self.points.popleft()
        if avait_des_points and (len(self.points) > 1 or self.visible_avant):
            self.update()
        self.visible_avant = len(self.points) > 1

    visible_avant = False

    def activer(self, actif):
        if actif:
            self.show()
            self.timer.start()
        else:
            self.timer.stop()
            self.points.clear()
            self.visible_avant = False
            self.hide()

    def paintEvent(self, _event):
        if len(self.points) < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        instant = time.monotonic()
        pts = list(self.points)
        for i, (a, b) in enumerate(itertools.pairwise(pts)):
            vie = max(0.0, 1 - (instant - b[2]) / self.opts.duree)
            if vie == 0:
                continue
            if self.opts.arc_en_ciel:
                c = QColor.fromHsvF((instant * 0.5 + i * 0.03) % 1.0, 1.0, 1.0)
            else:
                c = QColor(self.couleur)
            c.setAlphaF(vie)
            p.setPen(
                QPen(
                    c,
                    max(1.0, self.opts.taille * vie),
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            p.drawLine(QPointF(a[0], a[1]), QPointF(b[0], b[1]))


class Configuration(QDialog):
    def __init__(self, fenetre, reglages):
        super().__init__()
        self.fenetre = fenetre
        self.reglages = reglages
        self.setWindowTitle("Configuration de mousetrail")
        opts = fenetre.opts

        self.bouton_couleur = QPushButton()
        self.bouton_couleur.clicked.connect(self.choisir_couleur)
        self.montrer_couleur(QColor(opts.couleur))
        self.arc_en_ciel = QCheckBox()
        self.arc_en_ciel.setChecked(opts.arc_en_ciel)
        self.duree = self.champ_nombre(opts.duree, 60)
        self.taille = self.champ_nombre(opts.taille, 1000)

        b = QDialogButtonBox.StandardButton
        boutons = QDialogButtonBox(b.Ok | b.Cancel)
        boutons.button(b.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        self.accepted.connect(self.appliquer)

        formulaire = QFormLayout(self)
        formulaire.addRow("Couleur", self.bouton_couleur)
        formulaire.addRow("Arc-en-ciel", self.arc_en_ciel)
        formulaire.addRow("Durée (s)", self.duree)
        formulaire.addRow("Taille (px)", self.taille)
        formulaire.addRow(boutons)

    def champ_nombre(self, valeur, maximum):
        champ = QDoubleSpinBox()
        champ.setRange(0.01, maximum)
        champ.setValue(valeur)
        return champ

    def montrer_couleur(self, couleur):
        self.couleur = couleur
        pastille = QPixmap(16, 16)
        pastille.fill(couleur)
        self.bouton_couleur.setIcon(QIcon(pastille))
        self.bouton_couleur.setText(couleur.name())

    def choisir_couleur(self):
        couleur = QColorDialog.getColor(self.couleur, self, "Couleur")
        if couleur.isValid():
            self.montrer_couleur(couleur)

    def appliquer(self):
        valeurs = {
            "couleur": self.couleur.name(),
            "arc_en_ciel": self.arc_en_ciel.isChecked(),
            "duree": self.duree.value(),
            "taille": self.taille.value(),
        }
        for cle, valeur in valeurs.items():
            setattr(self.fenetre.opts, cle, valeur)
            self.reglages.setValue(cle, valeur)
        self.fenetre.couleur = self.couleur


def dessiner_icone():
    image = QPixmap(64, 64)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    points = [QPointF(8, 54), QPointF(22, 30), QPointF(40, 36), QPointF(54, 10)]
    for epaisseur, a, b in zip((4, 8, 13), points, points[1:]):
        p.setPen(QPen(QColor("#00c8ff"), epaisseur, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(a, b)
    p.end()
    return QIcon(image)


class Icone(QSystemTrayIcon):
    dialogue = None

    def __init__(self, fenetre, reglages):
        super().__init__(dessiner_icone())
        self.fenetre = fenetre
        self.reglages = reglages
        self.setToolTip("mousetrail")

        self.menu = QMenu()
        activer = self.menu.addAction("Activer")
        activer.setCheckable(True)
        activer.setChecked(True)
        activer.toggled.connect(fenetre.activer)
        self.menu.addAction("Configurer…").triggered.connect(self.configurer)
        self.menu.addAction("Quitter").triggered.connect(QApplication.quit)
        self.setContextMenu(self.menu)

    def configurer(self):
        if not (self.dialogue and self.dialogue.isVisible()):
            self.dialogue = Configuration(self.fenetre, self.reglages)
            self.dialogue.show()
        self.dialogue.raise_()
        self.dialogue.activateWindow()


def valeurs_enregistrees(reglages):
    """Réglages sauvegardés, sans les valeurs invalides."""

    def positif(v):
        return 0 < v < float("inf")

    valeurs = {}
    for cle, genre, valide in (
        ("couleur", str, lambda v: QColor(v).isValid()),
        ("arc_en_ciel", bool, lambda v: True),
        ("duree", float, positif),
        ("taille", float, positif),
    ):
        if reglages.contains(cle):
            try:
                valeur = reglages.value(cle, type=genre)
            except TypeError:  # valeur illisible
                continue
            # type= laisse passer les listes (valeur contenant une virgule)
            if isinstance(valeur, genre) and valide(valeur):
                valeurs[cle] = valeur
    return valeurs


def main():
    ap = argparse.ArgumentParser(description="Traînée de souris pour Linux (X11)")
    ap.add_argument("--couleur", default="#00c8ff", help="nom ou code, ex. red, #ff8800")
    ap.add_argument("--arc-en-ciel", action="store_true", help="couleurs changeantes")
    ap.add_argument("--duree", type=float, default=0.4, help="durée en secondes")
    ap.add_argument("--taille", type=float, default=10, help="épaisseur en pixels")
    reglages = QSettings("mousetrail", "mousetrail")
    ap.set_defaults(**valeurs_enregistrees(reglages))
    opts = ap.parse_args()
    if opts.duree <= 0 or opts.taille <= 0:
        ap.error("--duree et --taille doivent être supérieures à 0")
    if not QColor(opts.couleur).isValid():
        ap.error(f"couleur inconnue : {opts.couleur}")

    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv[:1])
    fenetre = Trainee(opts)
    fenetre.show()
    app.setQuitOnLastWindowClosed(False)
    icone = Icone(fenetre, reglages)
    icone.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
