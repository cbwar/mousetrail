"""Qt for X11: PyQt6, falling back to PyQt5."""

import os
import sys

if os.environ.get("XDG_SESSION_TYPE") == "wayland":
    sys.exit("Wayland session detected: this program only works on X11.")
os.environ["QT_QPA_PLATFORM"] = "xcb"

try:
    from PyQt6 import QtCore, QtGui, QtWidgets
except ImportError:
    from PyQt5 import QtCore, QtGui, QtWidgets

__all__ = ["QtCore", "QtGui", "QtWidgets"]
