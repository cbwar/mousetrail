"""X11 queries through xprop and libX11, for what Qt does not tell."""

import ctypes
import functools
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


@functools.cache
def connection():
    """libX11, a display of its own and its root window, or None if unavailable."""
    try:
        lib = ctypes.CDLL("libX11.so.6")
    except OSError:
        return None
    display_type, window = ctypes.c_void_p, ctypes.c_ulong
    int_out = ctypes.POINTER(ctypes.c_int)
    window_out = ctypes.POINTER(window)
    lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
    lib.XOpenDisplay.restype = display_type
    lib.XDefaultRootWindow.argtypes = [display_type]
    lib.XDefaultRootWindow.restype = window
    lib.XQueryPointer.argtypes = [
        display_type,
        window,
        *[window_out] * 2,
        *[int_out] * 4,
        ctypes.POINTER(ctypes.c_uint),
    ]
    display = lib.XOpenDisplay(None)
    if not display:
        return None
    return lib, display, lib.XDefaultRootWindow(display)


def left_button_pressed():
    """Whether the left mouse button is held, wherever the pointer is."""
    if not connection():
        return False
    lib, display, root = connection()
    window, position, mask = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_uint()
    outputs = [ctypes.byref(window)] * 2 + [ctypes.byref(position)] * 4
    lib.XQueryPointer(display, root, *outputs, ctypes.byref(mask))
    return bool(mask.value & (1 << 8))  # Button1Mask
