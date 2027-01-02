# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Mouse trail overlay for Linux, in Python 3.14 and PyQt6, managed with uv. It needs an X11 session with a compositor.

## Commands

```bash
uv sync                                  # install dependencies
uv run mousetrail                        # run the overlay (Ctrl+C to stop)
uv run mousetrail --rainbow --duration 0.4 --size 10     # --color "#00c8ff" for a fixed colour
uv run ruff check                        # lint (defaults + import sorting + security rules)
uv run ruff format                       # format (CI runs it with --check)
xvfb-run -a uv run --locked pytest       # tests (need Xvfb; they refuse to run on a real display)
./build-deb.sh                           # build dist/mousetrail_<version>_all.deb
```

Pull requests run `.github/workflows/checks.yml` (ruff and tests). The apt packages it installs are those Qt's
xcb plugin needs.

To release, bump `version` in `pyproject.toml`, run `uv lock`, commit, then push the matching `v<version>` tag:
`.github/workflows/deb.yml` calls the same checks, then builds the .deb and attaches it to a GitHub release. It fails if
the tag and the version differ. Keep third-party actions out of its release job, which has `contents: write`.

## Python versions

uv uses Python 3.14, but the .deb runs on the system Python and PyQt (Linux Mint 22: Python 3.12, PyQt6 6.6 or PyQt5
5.15). Keep the code compatible with 3.12; ruff's `target-version` is set accordingly.

## Architecture

The code is in `src/mousetrail/`; the `mousetrail` command and `python -m mousetrail` call `main()` in `__main__.py`
(command line). The other modules are `qt.py`, `trail.py`, `settings.py` (dialog and saved settings), `tray.py`,
`autostart.py` and `x11.py` (`xprop` and libX11 queries); `__init__.py` stays free of imports.

- `qt.py` is the only module that imports PyQt (PyQt6, falling back to PyQt5); the others use
  `from .qt import QtCore, QtGui, QtWidgets`. Use fully scoped enums (`QtCore.Qt.WindowType.X`), which both accept.
- The Wayland check and `QT_QPA_PLATFORM=xcb` are in `qt.py` and must stay before the Qt imports. Importing any module
  that uses Qt in a Wayland session exits the process.
- Single instance: `acquire_lock()` holds an `flock` in `XDG_RUNTIME_DIR`. It runs after option validation, so `--help`
  still works, and before anything is shown. Code or tests that run `main()` must isolate `XDG_RUNTIME_DIR`.
- `Trail` is a single transparent, click-through window covering the whole virtual desktop. It receives no mouse
  events: a 16 ms timer (`tick`, 50 ms while the cursor is still and the trail is gone) polls `QCursor.pos()`,
  converts it to window coordinates, and drops points older than `--duration`. `paintEvent` then draws each segment
  with opacity and width fading with age.
- The last point is always kept as the start of the next movement.
- With `--hide-fullscreen`, a 1 s timer hides the trail while the active window is fullscreen. `Trail.enabled` is the
  Enable choice and `active` what is applied; `refresh` is the only place that shows or hides.
- With `hide_dragging` (on by default), `tick` keeps only the current point while the left button is held. The button
  state comes from libX11 through `ctypes`: the click-through window gets no mouse events, and `xprop` cannot tell.
- Only the trail's bounding rectangle is repainted (a full repaint of the virtual desktop costs the X server and the
  compositor a lot), united with the previous one (`area`) so that expired segments are cleared. Its margin must cover
  anything `paintEvent` draws around the points.
- `TrayIcon` is the tray icon (Enable / Settings… / About… / Quit) and `SettingsDialog` its settings dialog. OK writes
  to the shared `opts` namespace, which the running `Trail` reads on each frame, and to `QSettings`. `Trail.color` is a
  `QColor` cached from `opts.color` and must be updated with it.
- On left click, `TrayIcon` places the menu itself, next to the panel: Qt ignores panels when there are several screens,
  hence `free_area` and `xprop` (package x11-utils). `grab_mouse` repeats the grab that Qt misses while the desktop
  holds the mouse.
- The About dialog reads the version with `importlib.metadata`; `build-deb.sh` writes the `.dist-info` it needs.
- Precedence is command line > saved settings > built-in defaults: `saved_settings` drops invalid saved values and
  `main` passes the rest to `ap.set_defaults()`.
- Start at login: the autostart file is the only state (no `QSettings` key). `src/mousetrail/mousetrail.desktop` is both
  the .deb menu entry and its template; `autostart.py` replaces the exact line `Exec=mousetrail`. Tests that open the
  dialog must isolate `XDG_CONFIG_HOME`.

Code, comments and messages are in English; README and PR/issue texts are in French.
