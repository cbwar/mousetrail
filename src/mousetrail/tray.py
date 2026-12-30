"""System tray icon."""

import platform
import re
import subprocess
from importlib.metadata import version

from .qt import QtCore, QtGui, QtWidgets
from .settings import SettingsDialog

ABOUT = """<h3>Mousetrail {version}</h3>
<p>Mouse trail for Linux (X11)</p>
<p><a href="https://github.com/cbwar/mousetrail">github.com/cbwar/mousetrail</a></p>
<p>Author: cbwar<br>License: GPL v3 or later</p>
<p>Python {python}, PyQt {pyqt}, Qt {qt}</p>"""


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


def free_area(screen):
    """Part of the screen outside the panels, which Qt ignores with several screens."""
    try:
        command = ["/usr/bin/xprop", "-root", "_NET_WORKAREA"]
        result = subprocess.run(command, check=False, capture_output=True, text=True)  # noqa: S603
        output = result.stdout
    except OSError:
        output = ""
    numbers = [int(n) for n in re.findall(r"\d+", output)[:4]]
    area = screen.availableGeometry()
    return area & QtCore.QRect(*numbers) if len(numbers) == 4 else area


class TrayIcon(QtWidgets.QSystemTrayIcon):
    dialog = None
    about = None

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
        self.menu.addAction("About…").triggered.connect(self.open_about)
        self.menu.addAction("Quit").triggered.connect(QtWidgets.QApplication.quit)
        self.setContextMenu(self.menu)
        self.activated.connect(self.on_activated)

    def on_activated(self, reason):
        if reason == self.ActivationReason.Trigger:  # left click; Qt handles the right one
            pos = QtGui.QCursor.pos()
            area = free_area(QtWidgets.QApplication.screenAt(pos))
            size = self.menu.sizeHint()
            x = max(area.left(), min(pos.x(), area.right() + 1 - size.width()))
            y = max(area.top(), min(pos.y(), area.bottom() + 1 - size.height()))
            self.menu.popup(QtCore.QPoint(x, y))
            self.grab_mouse()

    def grab_mouse(self):
        """Grab the mouse while the menu is open, so that a click elsewhere closes it.

        Repeated because it fails, unreported by Qt, while the desktop still holds the mouse.
        """
        if self.menu.isVisible():
            self.menu.windowHandle().setMouseGrabEnabled(True)
            QtCore.QTimer.singleShot(50, self.grab_mouse)

    def open_settings(self):
        if not (self.dialog and self.dialog.isVisible()):
            self.dialog = SettingsDialog(self.trail, self.settings)
            self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def open_about(self):
        if not self.about:
            self.about = QtWidgets.QMessageBox()
            self.about.setModal(False)  # keep the settings dialog usable
            self.about.setWindowTitle("About Mousetrail")
            self.about.setIconPixmap(self.icon().pixmap(64, 64))
            self.about.setText(
                ABOUT.format(
                    version=version("mousetrail"),
                    python=platform.python_version(),
                    pyqt=QtCore.PYQT_VERSION_STR,
                    qt=QtCore.qVersion(),
                )
            )
        self.about.show()
        self.about.raise_()
        self.about.activateWindow()
