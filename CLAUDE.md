# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Mouse trail overlay for Linux, in Python 3.14 and PyQt6, managed with uv. It needs an X11 session with a compositor.

## Commands

```bash
uv sync                                  # install dependencies
uv run mousetrail                        # run the overlay (Ctrl+C to stop)
uv run mousetrail --arc-en-ciel --duree 0.4 --taille 10   # --couleur "#00c8ff" for a fixed colour
uv run ruff check                        # lint (defaults + import sorting + security rules)
uv run ruff format                       # format (CI runs it with --check)
xvfb-run -a uv run --locked pytest       # tests (need Xvfb; they refuse to run on a real display)
./build-deb.sh                           # build dist/mousetrail_<version>_all.deb
```

Pull requests run `.github/workflows/verifications.yml` (ruff and tests). The apt packages it installs are those Qt's
xcb plugin needs.

To release, bump `version` in `pyproject.toml`, run `uv lock`, commit, then push the matching `v<version>` tag:
`.github/workflows/deb.yml` calls the same checks, then builds the .deb and attaches it to a GitHub release. It fails if
the tag and the version differ. Keep third-party actions out of its release job, which has `contents: write`.

## Python versions

uv uses Python 3.14, but the .deb runs on the system Python and PyQt (Linux Mint 22: Python 3.12, PyQt6 6.6 or PyQt5
5.15). Keep the code compatible with 3.12; ruff's `target-version` is set accordingly.

## Architecture

The code is in `src/mousetrail/`; the `mousetrail` command and `python -m mousetrail` call `main()` in `__main__.py`
(command line). The other modules are `qt.py`, `trainee.py`, `configuration.py` (dialog and saved settings) and
`icone.py`; `__init__.py` stays free of imports.

- `qt.py` is the only module that imports PyQt (PyQt6, falling back to PyQt5); the others use
  `from .qt import QtCore, QtGui, QtWidgets`. Use fully scoped enums (`QtCore.Qt.WindowType.X`), which both accept.
- The Wayland check and `QT_QPA_PLATFORM=xcb` are in `qt.py` and must stay before the Qt imports. Importing any module
  that uses Qt in a Wayland session exits the process.
- Single instance: `verrouiller()` holds an `flock` in `XDG_RUNTIME_DIR`. It runs after option validation, so `--help`
  still works, and before anything is shown. Code or tests that run `main()` must isolate `XDG_RUNTIME_DIR`.
- `Trainee` is a single transparent, click-through window covering the whole virtual desktop. It receives no mouse
  events: a 16 ms timer (`actualiser`) polls `QCursor.pos()`, converts it to window coordinates, and drops points older
  than `--duree`. `paintEvent` then draws each segment with opacity and width fading with age.
- The last point is always kept as the start of the next movement.
- Only the trail's bounding rectangle is repainted (a full repaint of the virtual desktop costs the X server and the
  compositor a lot), united with the previous one (`zone`) so that expired segments are cleared. Its margin must cover
  anything `paintEvent` draws around the points.
- `Icone` is the tray icon (Activer / Configurer… / Quitter) and `Configuration` its settings dialog. OK writes to the
  shared `opts` namespace, which the running `Trainee` reads on each frame, and to `QSettings`. `Trainee.couleur` is a
  `QColor` cached from `opts.couleur` and must be updated with it.
- Precedence is command line > saved settings > built-in defaults: `valeurs_enregistrees` drops invalid saved values and
  `main` passes the rest to `ap.set_defaults()`.
- Start at login: the autostart file is the only state (no `QSettings` key). `src/mousetrail/mousetrail.desktop` is both
  the .deb menu entry and its template; `demarrage.py` replaces the exact line `Exec=mousetrail`. Tests that open the
  dialog must isolate `XDG_CONFIG_HOME`.

Identifiers, comments, CLI options and messages are in French.
