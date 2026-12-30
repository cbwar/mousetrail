"""Fenêtre transparente qui dessine la traînée."""

import itertools
import math
import time
from collections import deque

from .qt import QtCore, QtGui, QtWidgets


class Trainee(QtWidgets.QWidget):
    def __init__(self, opts):
        super().__init__()
        self.opts = opts
        self.couleur = QtGui.QColor(opts.couleur)
        self.points = deque()  # (x, y, instant)

        w = QtCore.Qt.WindowType
        self.setWindowFlags(
            w.FramelessWindowHint
            | w.WindowStaysOnTopHint
            | w.Tool
            | w.X11BypassWindowManagerHint
            | w.WindowTransparentForInput
            | w.WindowDoesNotAcceptFocus
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)

        ecran = QtWidgets.QApplication.primaryScreen()
        self.ajuster(ecran.virtualGeometry())
        ecran.virtualGeometryChanged.connect(self.ajuster)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.actualiser)
        self.timer.start(16)  # environ 60 images/s

    def ajuster(self, geometrie):
        self.setGeometry(geometrie)

    def actualiser(self):
        instant = time.monotonic()
        pos = QtGui.QCursor.pos() - self.geometry().topLeft()
        x, y = pos.x(), pos.y()
        if not self.points or self.points[-1][:2] != (x, y):
            self.points.append((x, y, instant))
        # Le dernier point reste en mémoire : il sert de départ au mouvement suivant.
        while len(self.points) > 1 and instant - self.points[0][2] > self.opts.duree:
            self.points.popleft()
        zone = QtCore.QRect()
        if len(self.points) > 1:
            xs, ys, _ = zip(*self.points)
            # Demi-largeur du trait (1 px au minimum) et 1 px d'anticrénelage.
            # Borne haute : --taille inf ou démesurée ferait déborder le rectangle.
            marge = math.ceil(max(1.0, min(self.opts.taille, 100_000)) / 2) + 1
            coins = QtCore.QPoint(min(xs), min(ys)), QtCore.QPoint(max(xs), max(ys))
            zone = QtCore.QRect(*coins).adjusted(-marge, -marge, marge, marge)
        # L'ancienne zone est repeinte aussi, pour effacer ce qui a disparu.
        if not (zone.isNull() and self.zone.isNull()):
            self.update(zone.united(self.zone))
        self.zone = zone

    zone = QtCore.QRect()  # zone de la traînée à l'image précédente

    def activer(self, actif):
        if actif:
            self.show()
            self.timer.start()
        else:
            self.timer.stop()
            self.points.clear()
            self.zone = QtCore.QRect()
            self.hide()

    def paintEvent(self, _event):
        if len(self.points) < 2:
            return
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        instant = time.monotonic()
        pts = list(self.points)
        for i, (a, b) in enumerate(itertools.pairwise(pts)):
            vie = max(0.0, 1 - (instant - b[2]) / self.opts.duree)
            if vie == 0:
                continue
            if self.opts.arc_en_ciel:
                c = QtGui.QColor.fromHsvF((instant * 0.5 + i * 0.03) % 1.0, 1.0, 1.0)
            else:
                c = QtGui.QColor(self.couleur)
            c.setAlphaF(vie)
            p.setPen(
                QtGui.QPen(
                    c,
                    max(1.0, self.opts.taille * vie),
                    QtCore.Qt.PenStyle.SolidLine,
                    QtCore.Qt.PenCapStyle.RoundCap,
                )
            )
            p.drawLine(QtCore.QPointF(a[0], a[1]), QtCore.QPointF(b[0], b[1]))
