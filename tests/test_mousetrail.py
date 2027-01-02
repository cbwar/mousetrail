"""Tests of the settings, the dialog and the toggle, on a virtual X server."""

import os
import subprocess
import sys
from argparse import Namespace
from importlib.metadata import version
from unittest.mock import Mock

import pytest

from mousetrail import __main__, x11
from mousetrail import trail as trail_module
from mousetrail.qt import QtCore, QtGui, QtWidgets
from mousetrail.settings import SettingsDialog, saved_settings
from mousetrail.trail import Trail
from mousetrail.tray import TrayIcon

# The tests open windows: never on the user's desktop.
if "xvfb-run" not in os.environ.get("XAUTHORITY", ""):
    pytest.exit("Run the tests with: xvfb-run -a uv run --locked pytest", returncode=1)


@pytest.fixture(autouse=True)
def settings_file(tmp_path):
    """Temporary settings file, instead of the user's."""
    s = QtCore.QSettings
    s.setPath(s.Format.NativeFormat, s.Scope.UserScope, str(tmp_path))
    path = tmp_path / "mousetrail" / "mousetrail.conf"
    path.parent.mkdir()
    return path


@pytest.fixture(scope="session")
def app():
    return QtWidgets.QApplication([])


@pytest.fixture
def trail(app):
    options = {"color": "#00c8ff", "rainbow": False, "duration": 0.4, "size": 10}
    window = Trail(Namespace(**options, hide_fullscreen=False, hide_dragging=False))
    window.show()
    yield window
    window.set_active(False)


def open_settings_file():
    return QtCore.QSettings("mousetrail", "mousetrail")


def write_settings(settings_file, content):
    settings_file.write_text(f"[General]\n{content}\n")


def click(dialog, button):
    buttons = dialog.findChild(QtWidgets.QDialogButtonBox)
    buttons.button(getattr(QtWidgets.QDialogButtonBox.StandardButton, button)).click()


def test_valid_values_restored_with_their_type(settings_file):
    content = (
        "color=red\nrainbow=false\nduration=2\nsize=12.5\nhide_fullscreen=true\nhide_dragging=true"
    )
    write_settings(settings_file, content)
    values = saved_settings(open_settings_file())
    expected = {"color": "red", "rainbow": False, "duration": 2.0, "size": 12.5}
    assert values == {**expected, "hide_fullscreen": True, "hide_dragging": True}
    assert [type(v) for v in values.values()] == [str, bool, float, float, bool, bool]


@pytest.mark.parametrize(
    "content",
    [
        "color=zzz\nduration=-1\nsize=abc",
        "color=a, b\nrainbow=1, 2\nduration=1, 2\nsize=",
        "color=@Invalid()\nduration=inf\nsize=nan",
        "\x00[[[",
        "couleur=red\narc_en_ciel=true\nduree=2\ntaille=12",
    ],
    ids=["invalid", "commas", "special", "corrupt", "old_keys"],
)
def test_invalid_values_ignored(settings_file, content):
    write_settings(settings_file, content)
    assert saved_settings(open_settings_file()) == {}


@pytest.fixture(autouse=True)
def isolated_lock(tmp_path, monkeypatch):
    """The single-instance lock must not be the user's."""
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))


class Stop(Exception):
    pass


def launch(monkeypatch, *arguments):
    """Run main() up to the creation of the trail and return its options."""
    trail = Mock(side_effect=Stop)
    monkeypatch.setattr(sys, "argv", ["mousetrail", *arguments])
    monkeypatch.setattr(__main__, "Trail", trail)
    monkeypatch.setattr(QtWidgets, "QApplication", Mock())
    with pytest.raises(Stop):
        __main__.main()
    return trail.call_args.args[0]


def test_precedence_command_line_then_saved_then_default(settings_file, monkeypatch):
    write_settings(settings_file, "color=red\nduration=2")
    opts = launch(monkeypatch, "--color", "blue")
    assert (opts.color, opts.duration, opts.size) == ("blue", 2.0, 10)


@pytest.mark.parametrize(
    ("arguments", "name", "expected"),
    [
        ([], "hide_fullscreen", False),
        (["--hide-fullscreen"], "hide_fullscreen", True),
        ([], "hide_dragging", True),
        (["--no-hide-dragging"], "hide_dragging", False),
    ],
)
def test_hide_options(monkeypatch, arguments, name, expected):
    assert getattr(launch(monkeypatch, *arguments), name) is expected


def test_saved_hide_dragging_off_is_kept(settings_file, monkeypatch):
    write_settings(settings_file, "hide_dragging=false")
    assert launch(monkeypatch).hide_dragging is False


@pytest.mark.parametrize("arguments", [["--duration", "0"], ["--size", "-1"], ["--color", "zzz"]])
def test_invalid_option_rejected(monkeypatch, arguments):
    with pytest.raises(SystemExit) as error:
        launch(monkeypatch, *arguments)
    assert error.value.code == 2


def test_second_instance_refused(monkeypatch):
    launch(monkeypatch)
    with pytest.raises(SystemExit) as error:
        launch(monkeypatch)
    assert error.value.code == "Mousetrail is already running."


@pytest.mark.parametrize("button", ["Ok", "Cancel"], ids=["ok", "cancel"])
def test_dialog_applies_and_saves_on_ok_only(trail, button):
    before = dict(vars(trail.opts))
    dialog = SettingsDialog(trail, open_settings_file())
    dialog.show_color(QtGui.QColor("#ff0000"))
    dialog.rainbow_box.setChecked(True)
    dialog.duration_field.setValue(1.5)
    dialog.size_field.setValue(20)
    dialog.fullscreen_box.setChecked(True)
    dialog.dragging_box.setChecked(True)
    click(dialog, button)

    choice = {"color": "#ff0000", "rainbow": True, "duration": 1.5, "size": 20.0}
    choice["hide_fullscreen"] = choice["hide_dragging"] = True
    ok = button == "Ok"
    assert vars(trail.opts) == (choice if ok else before)
    assert trail.color.name() == (choice if ok else before)["color"]
    assert saved_settings(open_settings_file()) == (choice if ok else {})


@pytest.fixture(autouse=True)
def autostart(tmp_path, monkeypatch):
    """Temporary autostart file, instead of the user's."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    return tmp_path / "autostart" / "mousetrail.desktop"


def confirm(trail, check, button="Ok"):
    """Open the dialog, set the box, click and return its state on opening."""
    dialog = SettingsDialog(trail, open_settings_file())
    before = dialog.autostart_box.isChecked()
    dialog.autostart_box.setChecked(check)
    click(dialog, button)
    return before


def test_autostart_box_creates_and_removes_the_file(trail, autostart):
    confirm(trail, True, "Cancel")
    assert not autostart.exists()
    confirm(trail, True)
    assert confirm(trail, False, "Cancel")
    autostart.write_text("edited")
    confirm(trail, True)  # box unchanged: the file is not rewritten
    assert autostart.read_text() == "edited"
    confirm(trail, False)
    assert not autostart.exists()


def test_entry_disabled_by_the_desktop_is_enabled_again(trail, autostart):
    confirm(trail, True)
    autostart.write_text(autostart.read_text() + "X-GNOME-Autostart-enabled=false\n")
    assert not confirm(trail, True)
    assert "enabled=false" not in autostart.read_text()


@pytest.mark.parametrize(
    ("program", "command"),
    [
        ("/usr/bin/mousetrail", "mousetrail"),
        ("/a b/$x/100%/mousetrail", r'''"/a b/\\$x/100%%/mousetrail"'''),
    ],
    ids=["package", "special_path"],
)
def test_autostart_command(trail, autostart, monkeypatch, program, command):
    monkeypatch.setattr(sys, "argv", [program])
    confirm(trail, True)
    assert f"Exec={command}\n" in autostart.read_text()


def test_write_failure_does_not_crash(trail, autostart, capsys):
    autostart.parent.write_text("a file instead of the directory")
    confirm(trail, True)
    assert "unchanged" in capsys.readouterr().err


@pytest.mark.parametrize("reason, visible", [("Trigger", True), ("Context", False)])
def test_left_click_opens_the_menu(trail, reason, visible):
    tray = TrayIcon(trail, open_settings_file())
    tray.activated.emit(getattr(tray.ActivationReason, reason))
    assert tray.menu.isVisible() == visible
    tray.menu.close()


def test_menu_stays_clear_of_the_panel(trail, monkeypatch):
    screen = QtWidgets.QApplication.primaryScreen().geometry()
    area = screen.adjusted(0, 0, 0, -40)
    output = f"_NET_WORKAREA(CARDINAL) = 0, 0, {area.width()}, {area.height()}"
    monkeypatch.setattr("subprocess.run", Mock(return_value=Mock(stdout=output)))
    QtGui.QCursor.setPos(screen.bottomRight())
    tray = TrayIcon(trail, open_settings_file())
    tray.activated.emit(tray.ActivationReason.Trigger)
    assert tray.menu.geometry().bottomRight() == area.bottomRight()
    tray.menu.close()


def test_deactivating_stops_clears_and_hides(trail):
    trail.points.extend([(0, 0, 0.0), (5, 5, 0.0)])
    trail.set_active(False)
    assert not trail.timer.isActive()
    assert not trail.points
    assert not trail.isVisible()
    trail.set_active(True)
    assert trail.timer.isActive()
    assert trail.isVisible()


def test_hidden_while_fullscreen(trail, monkeypatch):
    fullscreen = Mock(return_value=True)
    monkeypatch.setattr(trail_module, "fullscreen_active", fullscreen)
    trail.refresh()
    assert trail.isVisible()
    fullscreen.assert_not_called()  # option off

    trail.opts.hide_fullscreen = True
    trail.refresh()
    assert not trail.isVisible()
    assert not trail.timer.isActive()
    fullscreen.return_value = False
    trail.refresh()
    assert trail.isVisible()
    assert trail.timer.isActive()

    fullscreen.return_value = True
    trail.refresh()
    trail.opts.hide_fullscreen = False
    trail.refresh()
    assert trail.isVisible()


def test_leaving_fullscreen_does_not_enable(trail, monkeypatch):
    fullscreen = Mock(return_value=True)
    monkeypatch.setattr(trail_module, "fullscreen_active", fullscreen)
    trail.opts.hide_fullscreen = True
    trail.refresh()
    trail.set_active(False)
    fullscreen.reset_mock()
    fullscreen.return_value = False
    trail.refresh()
    assert not trail.isVisible()
    fullscreen.assert_not_called()  # disabled
    fullscreen.return_value = True
    trail.set_active(True)
    assert not trail.isVisible()


@pytest.mark.parametrize(
    ("window", "state", "expected"),
    [
        ("window id # 0x3a00007", "_NET_WM_STATE(ATOM) = _NET_WM_STATE_FULLSCREEN", True),
        ("window id # 0x3a00007", "_NET_WM_STATE(ATOM) = _NET_WM_STATE_FOCUSED", False),
        ("", "_NET_WM_STATE_FULLSCREEN", False),
    ],
    ids=["fullscreen", "window", "no_active_window"],
)
def test_fullscreen_active(monkeypatch, window, state, expected):
    outputs = {"-root": window, "-id": state}
    run = Mock(side_effect=lambda command, **_: Mock(stdout=outputs[command[1]]))
    monkeypatch.setattr("subprocess.run", run)
    assert x11.fullscreen_active() == expected


@pytest.mark.parametrize("error", [OSError, subprocess.TimeoutExpired("xprop", 1)])
def test_xprop_failure_is_not_fullscreen(monkeypatch, error):
    monkeypatch.setattr("subprocess.run", Mock(side_effect=error))
    assert not x11.fullscreen_active()


def test_nothing_drawn_while_dragging(trail, monkeypatch):
    pressed = Mock(return_value=True)
    monkeypatch.setattr(trail_module, "left_button_pressed", pressed)

    def move(x, y):
        QtGui.QCursor.setPos(trail.geometry().topLeft() + QtCore.QPoint(x, y))
        trail.tick()
        return [point[:2] for point in trail.points]

    move(10, 10)
    assert move(50, 50) == [(10, 10), (50, 50)]
    pressed.assert_not_called()  # option off

    trail.opts.hide_dragging = True
    previous = QtCore.QRect(trail.area)
    update = Mock()
    monkeypatch.setattr(trail, "update", update)
    assert move(100, 100) == [(100, 100)]
    update.assert_called_once_with(previous)  # erased
    assert move(200, 200) == [(200, 200)]
    assert trail.isVisible()
    pressed.return_value = False
    assert move(210, 200) == [(200, 200), (210, 200)]


def test_timer_slows_down_when_idle(trail, monkeypatch):
    clock = Mock()
    monkeypatch.setattr(trail_module.time, "monotonic", clock)

    def tick(now, x):
        clock.return_value = now
        QtGui.QCursor.setPos(trail.geometry().topLeft() + QtCore.QPoint(x, 10))
        trail.tick()
        return trail.timer.interval()

    tick(0, 10)
    assert tick(0.1, 50) == 16
    assert tick(0.2, 50) == 16  # still fading
    assert tick(1, 50) == 50
    assert tick(2, 90) == 16  # moving again, although the old point is already gone


def test_left_button_released():
    assert x11.left_button_pressed() is False


@pytest.mark.parametrize(
    "library",
    [Mock(side_effect=OSError), Mock(return_value=Mock(XOpenDisplay=Mock(return_value=None)))],
    ids=["no_library", "no_display"],
)
def test_button_unknown_is_not_pressed(monkeypatch, library):
    monkeypatch.setattr("ctypes.CDLL", library)
    x11.connection.cache_clear()
    assert x11.left_button_pressed() is False
    x11.connection.cache_clear()


def test_about_shows_the_version(trail):
    tray = TrayIcon(trail, open_settings_file())
    next(a for a in tray.menu.actions() if a.text() == "About…").trigger()
    assert tray.about.isVisible()
    assert f"Mousetrail {version('mousetrail')}<" in tray.about.text()
    tray.about.close()
