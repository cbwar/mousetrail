"""Icône de la zone de notification."""

from .configuration import Configuration
from .qt import QtCore, QtGui, QtWidgets


def dessiner_icone():
    image = QtGui.QPixmap(64, 64)
    image.fill(QtCore.Qt.GlobalColor.transparent)
    p = QtGui.QPainter(image)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    points = [
        QtCore.QPointF(8, 54),
        QtCore.QPointF(22, 30),
        QtCore.QPointF(40, 36),
        QtCore.QPointF(54, 10),
    ]
    for epaisseur, a, b in zip((4, 8, 13), points, points[1:]):
        p.setPen(
            QtGui.QPen(
                QtGui.QColor("#00c8ff"),
                epaisseur,
                QtCore.Qt.PenStyle.SolidLine,
                QtCore.Qt.PenCapStyle.RoundCap,
            )
        )
        p.drawLine(a, b)
    p.end()
    return QtGui.QIcon(image)


class Icone(QtWidgets.QSystemTrayIcon):
    dialogue = None

    def __init__(self, fenetre, reglages):
        super().__init__(dessiner_icone())
        self.fenetre = fenetre
        self.reglages = reglages
        self.setToolTip("mousetrail")

        self.menu = QtWidgets.QMenu()
        activer = self.menu.addAction("Activer")
        activer.setCheckable(True)
        activer.setChecked(True)
        activer.toggled.connect(fenetre.activer)
        self.menu.addAction("Configurer…").triggered.connect(self.configurer)
        self.menu.addAction("Quitter").triggered.connect(QtWidgets.QApplication.quit)
        self.setContextMenu(self.menu)

    def configurer(self):
        if not (self.dialogue and self.dialogue.isVisible()):
            self.dialogue = Configuration(self.fenetre, self.reglages)
            self.dialogue.show()
        self.dialogue.raise_()
        self.dialogue.activateWindow()
