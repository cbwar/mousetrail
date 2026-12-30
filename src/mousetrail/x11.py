"""X11 queries through xprop, for what Qt does not tell."""

import re
import subprocess


def xprop(*args):
    """Output of xprop, empty if it cannot run or does not answer."""
    try:
        command = ["/usr/bin/xprop", *args]
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=1)  # noqa: S603
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout


def fullscreen_active():
    """Whether the focused window is fullscreen."""
    window = re.search("0x[0-9a-f]+", xprop("-root", "_NET_ACTIVE_WINDOW"))
    if not window:
        return False
    return "_NET_WM_STATE_FULLSCREEN" in xprop("-id", window[0], "_NET_WM_STATE")
