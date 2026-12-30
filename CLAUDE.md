# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Mouse trail overlay for Linux, in Python 3.14 and PyQt6, managed with uv. It needs an X11 session with a compositor.

## Commands

```bash
uv sync                                  # install dependencies
uv run mousetrail                        # run the overlay (Ctrl+C to stop)
uv run mousetrail --arc-en-ciel --duree 0.4 --taille 10   # --couleur "#00c8ff" for a fixed colour
uv build                                 # build the package
```

No tests or linter are configured.

## Architecture

All the code is in `src/mousetrail/__init__.py`; the `mousetrail` command calls its `main()`.

- The Wayland check and `QT_QPA_PLATFORM=xcb` run at import time and must stay before the Qt imports. Importing the
  module in a Wayland session exits the process.
- Qt is imported from PyQt6 with a PyQt5 fallback: keep the import lists in sync and use fully scoped enums
  (`Qt.WindowType.X`), which both accept.
- `Trainee` is a single transparent, click-through window covering the whole virtual desktop. It receives no mouse
  events: a 16 ms timer (`actualiser`) polls `QCursor.pos()`, converts it to window coordinates, and drops points older
  than `--duree`. `paintEvent` then draws each segment with opacity and width fading with age.
- The last point is always kept as the start of the next movement, and `visible_avant` triggers one final repaint to
  clear the trail once it has expired.
- `Icone` is the tray icon (Activer / Configurer… / Quitter) and `Configuration` its settings dialog. OK writes to the
  shared `opts` namespace, which the running `Trainee` reads on each frame, and to `QSettings`. `Trainee.couleur` is a
  `QColor` cached from `opts.couleur` and must be updated with it.
- Precedence is command line > saved settings > built-in defaults: `valeurs_enregistrees` drops invalid saved values and
  `main` passes the rest to `ap.set_defaults()`.

Identifiers, comments, CLI options and messages are in French.
