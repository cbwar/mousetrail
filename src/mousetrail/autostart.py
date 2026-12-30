"""Start at login (XDG autostart)."""

import os
import sys
from pathlib import Path

from .qt import QtCore


def autostart_file():
    paths = QtCore.QStandardPaths
    config = paths.writableLocation(paths.StandardLocation.GenericConfigLocation)
    return Path(config, "autostart", "mousetrail.desktop")


def autostart_enabled():
    try:
        lines = autostart_file().read_text(errors="replace").splitlines()
    except OSError:
        return False
    # An entry can be disabled without being removed, as Cinnamon does.
    return not {"X-GNOME-Autostart-enabled=false", "Hidden=true"} & set(lines)


def quote(argument):
    """Argument of an Exec line, per the Desktop Entry specification."""
    for char in '\\"`$':  # backslash first
        argument = argument.replace(char, "\\" + char)
    # Backslashes are doubled a second time (value of type string).
    return '"' + argument.replace("\\", "\\\\").replace("%", "%%") + '"'


def desktop_entry():
    """The package's menu entry, with the command used for this launch."""
    text = Path(__file__).with_name("mousetrail.desktop").read_text()
    program = os.path.abspath(sys.argv[0])
    if os.path.realpath(program) == "/usr/bin/mousetrail":
        return text
    if program.endswith("__main__.py"):  # python -m mousetrail
        command = f"{quote(sys.executable)} -m mousetrail"
    else:
        command = quote(program)
    return text.replace("Exec=mousetrail\n", f"Exec={command}\n")


def set_autostart(enabled):
    file = autostart_file()
    try:
        if enabled:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(desktop_entry())
        else:
            file.unlink(missing_ok=True)
    except OSError as error:
        print(f"Start at login unchanged: {error}", file=sys.stderr)
