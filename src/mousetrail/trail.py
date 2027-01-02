"""Transparent window that draws the trail."""

import itertools
import math
import time
from collections import deque

from .qt import QtCore, QtGui, QtWidgets
from .x11 import fullscreen_active, left_button_pressed


class Trail(QtWidgets.QWidget):
    def __init__(self, opts):
        super().__init__()
        self.opts = opts
        self.color = QtGui.QColor(opts.color)
        self.points = deque()  # (x, y, time)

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

        screen = QtWidgets.QApplication.primaryScreen()
        self.fit(screen.virtualGeometry())
        screen.virtualGeometryChanged.connect(self.fit)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)  # about 60 frames/s

        self.fullscreen_timer = QtCore.QTimer(self)
        self.fullscreen_timer.timeout.connect(self.refresh)
        self.fullscreen_timer.start(1000)

    def fit(self, geometry):
        self.setGeometry(geometry)

    def tick(self):
        now = time.monotonic()
        pos = QtGui.QCursor.pos() - self.geometry().topLeft()
        x, y = pos.x(), pos.y()
        moved = not self.points or self.points[-1][:2] != (x, y)
        if moved:
            self.points.append((x, y, now))
        dragging = self.opts.hide_dragging and left_button_pressed()
        # The last point is kept: the next movement starts from it.
        while len(self.points) > 1 and (dragging or now - self.points[0][2] > self.opts.duration):
            self.points.popleft()
        # Poll less often while idle. Set only on change: it restarts the timer.
        interval = 16 if moved or len(self.points) > 1 else 50
        if interval != self.timer.interval():
            self.timer.setInterval(interval)
        area = QtCore.QRect()
        if len(self.points) > 1:
            xs, ys, _ = zip(*self.points)
            # Half the line width (at least 1 px wide) and 1 px of antialiasing.
            # Upper bound: an infinite or huge --size would overflow the rectangle.
            margin = math.ceil(max(1.0, min(self.opts.size, 100_000)) / 2) + 1
            corners = QtCore.QPoint(min(xs), min(ys)), QtCore.QPoint(max(xs), max(ys))
            area = QtCore.QRect(*corners).adjusted(-margin, -margin, margin, margin)
        # The previous area is repainted too, to erase what is gone.
        if not (area.isNull() and self.area.isNull()):
            self.update(area.united(self.area))
        self.area = area

    area = QtCore.QRect()  # trail area in the previous frame

    enabled = True  # the Enable choice of the user
    active = True  # enabled and not hidden by a fullscreen window

    def set_active(self, enabled):
        self.enabled = enabled
        self.refresh()

    def refresh(self):
        active = self.enabled and not (self.opts.hide_fullscreen and fullscreen_active())
        if active == self.active:
            return
        self.active = active
        if active:
            self.show()
            self.timer.start()
        else:
            self.timer.stop()
            self.points.clear()
            self.area = QtCore.QRect()
            self.hide()

    def paintEvent(self, _event):
        if len(self.points) < 2:
            return
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        now = time.monotonic()
        pts = list(self.points)
        for i, (a, b) in enumerate(itertools.pairwise(pts)):
            life = max(0.0, 1 - (now - b[2]) / self.opts.duration)
            if life == 0:
                continue
            if self.opts.rainbow:
                c = QtGui.QColor.fromHsvF((now * 0.5 + i * 0.03) % 1.0, 1.0, 1.0)
            else:
                c = QtGui.QColor(self.color)
            c.setAlphaF(life)
            p.setPen(
                QtGui.QPen(
                    c,
                    max(1.0, self.opts.size * life),
                    QtCore.Qt.PenStyle.SolidLine,
                    QtCore.Qt.PenCapStyle.RoundCap,
                )
            )
            p.drawLine(QtCore.QPointF(a[0], a[1]), QtCore.QPointF(b[0], b[1]))
