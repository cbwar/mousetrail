"""Settings dialog and saved settings."""

from .autostart import autostart_enabled, set_autostart
from .qt import QtGui, QtWidgets


class SettingsDialog(QtWidgets.QDialog):
    def __init__(self, trail, settings):
        super().__init__()
        self.trail = trail
        self.settings = settings
        self.setWindowTitle("Mousetrail settings")
        opts = trail.opts

        self.color_button = QtWidgets.QPushButton()
        self.color_button.clicked.connect(self.choose_color)
        self.show_color(QtGui.QColor(opts.color))
        self.rainbow_box = QtWidgets.QCheckBox()
        self.rainbow_box.setChecked(opts.rainbow)
        self.duration_field = self.number_field(opts.duration, 60)
        self.size_field = self.number_field(opts.size, 1000)
        self.fullscreen_box = QtWidgets.QCheckBox()
        self.fullscreen_box.setChecked(opts.hide_fullscreen)
        self.dragging_box = QtWidgets.QCheckBox()
        self.dragging_box.setChecked(opts.hide_dragging)
        self.autostart_box = QtWidgets.QCheckBox()
        self.autostart_box.setChecked(autostart_enabled())

        b = QtWidgets.QDialogButtonBox.StandardButton
        buttons = QtWidgets.QDialogButtonBox(b.Ok | b.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.accepted.connect(self.apply)

        form = QtWidgets.QFormLayout(self)
        form.addRow("Color", self.color_button)
        form.addRow("Rainbow", self.rainbow_box)
        form.addRow("Duration (s)", self.duration_field)
        form.addRow("Size (px)", self.size_field)
        form.addRow("Hide in fullscreen apps", self.fullscreen_box)
        form.addRow("Hide while dragging", self.dragging_box)
        form.addRow("Start at login", self.autostart_box)
        form.addRow(buttons)

    def number_field(self, value, maximum):
        field = QtWidgets.QDoubleSpinBox()
        field.setRange(0.01, maximum)
        field.setValue(value)
        return field

    def show_color(self, color):
        self.color = color
        swatch = QtGui.QPixmap(16, 16)
        swatch.fill(color)
        self.color_button.setIcon(QtGui.QIcon(swatch))
        self.color_button.setText(color.name())

    def choose_color(self):
        color = QtWidgets.QColorDialog.getColor(self.color, self, "Color")
        if color.isValid():
            self.show_color(color)

    def apply(self):
        values = {
            "color": self.color.name(),
            "rainbow": self.rainbow_box.isChecked(),
            "duration": self.duration_field.value(),
            "size": self.size_field.value(),
            "hide_fullscreen": self.fullscreen_box.isChecked(),
            "hide_dragging": self.dragging_box.isChecked(),
        }
        for key, value in values.items():
            setattr(self.trail.opts, key, value)
            self.settings.setValue(key, value)
        self.trail.color = self.color
        # Without a change, the existing file (and any edits to it) is left as is.
        if self.autostart_box.isChecked() != autostart_enabled():
            set_autostart(self.autostart_box.isChecked())


def saved_settings(settings):
    """Saved settings, without the invalid values."""

    def is_positive(v):
        return 0 < v < float("inf")

    values = {}
    for key, kind, is_valid in (
        ("color", str, lambda v: QtGui.QColor(v).isValid()),
        ("rainbow", bool, lambda v: True),
        ("duration", float, is_positive),
        ("size", float, is_positive),
        ("hide_fullscreen", bool, lambda v: True),
        ("hide_dragging", bool, lambda v: True),
    ):
        if settings.contains(key):
            try:
                value = settings.value(key, type=kind)
            except TypeError:  # unreadable value
                continue
            # type= lets lists through (value containing a comma)
            if isinstance(value, kind) and is_valid(value):
                values[key] = value
    return values
