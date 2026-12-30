"""Mouse trail for Linux (X11 session with a compositor).

Usage: mousetrail [--color "#00c8ff"] [--rainbow]
                  [--duration 0.4] [--size 10] [--hide-fullscreen]
                  [--no-hide-dragging]
Stop: Ctrl+C
"""

import argparse
import fcntl
import os
import signal
import sys

from .qt import QtCore, QtGui, QtWidgets
from .settings import saved_settings
from .trail import Trail
from .tray import TrayIcon


def acquire_lock():
    """Take the single-instance lock, which the kernel releases when the process dies."""
    paths = QtCore.QStandardPaths
    directory = paths.writableLocation(paths.StandardLocation.RuntimeLocation)
    if not directory:  # Qt rejects a runtime directory that is not private
        sys.exit("No usable runtime directory.")
    lock_file = os.path.join(directory, "mousetrail.lock")
    # The descriptor stays open: closing it would release the lock.
    descriptor = os.open(lock_file, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Mousetrail is already running.")


def main():
    ap = argparse.ArgumentParser(description="Mouse trail for Linux (X11)")
    ap.add_argument("--color", default="#00c8ff", help="name or code, e.g. red, #ff8800")
    ap.add_argument("--rainbow", action="store_true", help="changing colors")
    ap.add_argument("--duration", type=float, default=0.4, help="duration in seconds")
    ap.add_argument("--size", type=float, default=10, help="thickness in pixels")
    ap.add_argument("--hide-fullscreen", action="store_true", help="hide in fullscreen")
    ap.add_argument(
        "--hide-dragging",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="hide while dragging",
    )
    settings = QtCore.QSettings("mousetrail", "mousetrail")
    ap.set_defaults(**saved_settings(settings))
    opts = ap.parse_args()
    if opts.duration <= 0 or opts.size <= 0:
        ap.error("--duration and --size must be greater than 0")
    if not QtGui.QColor(opts.color).isValid():
        ap.error(f"unknown color: {opts.color}")

    acquire_lock()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QtWidgets.QApplication(sys.argv[:1])
    trail = Trail(opts)
    trail.show()
    app.setQuitOnLastWindowClosed(False)
    tray = TrayIcon(trail, settings)
    tray.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
