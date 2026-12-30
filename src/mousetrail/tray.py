"""System tray icon."""

from .qt import QtCore, QtGui, QtWidgets
from .settings import SettingsDialog


def draw_icon():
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
    for width, a, b in zip((4, 8, 13), points, points[1:]):
        p.setPen(
            QtGui.QPen(
                QtGui.QColor("#00c8ff"),
                width,
                QtCore.Qt.PenStyle.SolidLine,
                QtCore.Qt.PenCapStyle.RoundCap,
            )
        )
        p.drawLine(a, b)
    p.end()
    return QtGui.QIcon(image)


class TrayIcon(QtWidgets.QSystemTrayIcon):
    dialog = None

    def __init__(self, trail, settings):
        super().__init__(draw_icon())
        self.trail = trail
        self.settings = settings
        self.setToolTip("mousetrail")

        self.menu = QtWidgets.QMenu()
        enable = self.menu.addAction("Enable")
        enable.setCheckable(True)
        enable.setChecked(True)
        enable.toggled.connect(trail.set_active)
        self.menu.addAction("Settings…").triggered.connect(self.open_settings)
        self.menu.addAction("Quit").triggered.connect(QtWidgets.QApplication.quit)
        self.setContextMenu(self.menu)

    def open_settings(self):
        if not (self.dialog and self.dialog.isVisible()):
            self.dialog = SettingsDialog(self.trail, self.settings)
            self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
