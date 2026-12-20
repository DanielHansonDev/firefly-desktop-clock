"""Daily schedule editing and an isolated visual preview."""

from dataclasses import replace
from datetime import date, datetime, time

from PySide6.QtCore import QSignalBlocker, Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QGroupBox, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QTimeEdit, QVBoxLayout, QWidget,
)

from choice_controls import PixelSlider, SwatchPicker
from clock_display import ClockDisplay
from configuration import BACKGROUNDS, FOREGROUNDS, PADDING_RANGE, SIZE_RANGE
from display_styles import DISPLAY_STYLES
from scheduler import Overrides, Profile, active_profile, effective_appearance, format_minute
from settings_widgets import Switch, description, heading, panel
from time_range import TimeRangeEditor


def time_editor(minute):
    editor = QTimeEdit(QTime(*divmod(minute, 60)))
    editor.setDisplayFormat("HH:mm")
    return editor


def editor_minute(editor):
    chosen = editor.time()
    return chosen.hour() * 60 + chosen.minute()


class ProfileEditor(QDialog):
    def __init__(self, parent, profile, save_profile, base_appearance):
        super().__init__(parent)
        self.save_profile = save_profile
        self.setWindowTitle("Edit Schedule Profile" if profile.name else "Add Schedule Profile")
        self.name = QLineEdit(profile.name)
        self.name.setPlaceholderText("Evening")
        self.time_range = TimeRangeEditor(profile.start, profile.end)
        self.enabled = QCheckBox("Enable this profile")
        self.enabled.setChecked(profile.enabled)

        form = QFormLayout()
        form.addRow("&Name", self.name)
        form.addRow(self.time_range)
        form.addRow(self.enabled)

        override_fields = QGroupBox("What changes during this time?")
        override_form = QFormLayout(override_fields)
        style = QComboBox()
        style.addItem("Inherit", None)
        for choice in DISPLAY_STYLES:
            style.addItem(choice, choice)
        style.setCurrentIndex(style.findData(profile.overrides.style))
        override_form.addRow("Display style", style)
        self.overrides = {"style": style.currentData}
        for key, label, colors in (
            ("foreground", "Text color", FOREGROUNDS),
            ("background", "Background", BACKGROUNDS),
        ):
            picker = SwatchPicker(colors, label, allow_inherit=True)
            picker.set_value(getattr(profile.overrides, key))
            override_form.addRow(label, picker)
            self.overrides[key] = picker.value
        for key, label, limits, step in (
            ("size", "Size", SIZE_RANGE, 24),
            ("padding", "Padding", PADDING_RANGE, 4),
        ):
            control = PixelSlider(label, limits, step)
            value = getattr(profile.overrides, key)
            control.set_value(getattr(base_appearance, key) if value is None else value)
            inherit = QCheckBox("Inherit")
            inherit.setAccessibleName(f"Inherit {label.lower()}")
            inherit.setChecked(value is None)
            control.setEnabled(value is not None)
            inherit.toggled.connect(control.setDisabled)
            row = QHBoxLayout()
            row.addWidget(control, stretch=1)
            row.addWidget(inherit)
            override_form.addRow(label, row)
            self.overrides[key] = lambda slider=control, checkbox=inherit: (
                None if checkbox.isChecked() else slider.value()
            )

        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.hide()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.submit)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(description("Choose Inherit to keep your usual settings."))
        layout.addWidget(override_fields)
        layout.addWidget(self.error)
        layout.addWidget(buttons)
        self.resize(626, self.sizeHint().height())

    def submit(self):
        start, end = self.time_range.values()
        profile = Profile(
            self.name.text().strip(), start, end,
            self.enabled.isChecked(), Overrides(**{key: read() for key, read in self.overrides.items()}),
        )
        error = self.save_profile(profile)
        if error:
            self.error.setText(error)
            self.error.show()
        else:
            self.accept()


class ScheduleTab(QWidget):
    def __init__(self, preferences):
        super().__init__()
        self.preferences = preferences
        self.master = Switch("Change the clock automatically")
        self.master.toggled.connect(self.toggle_schedule)

        self.profiles = QListWidget()
        self.profiles.setMinimumHeight(92)
        self.profiles.setMaximumHeight(126)
        self.profiles.setSpacing(2)
        self.profiles.currentRowChanged.connect(self.update_buttons)
        self.profiles.itemChanged.connect(self.toggle_profile)

        add = QPushButton("Add profile")
        add.setObjectName("primary")
        add.clicked.connect(self.add_profile)
        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.edit_profile)
        self.delete_button = QPushButton("Delete")
        self.delete_button.clicked.connect(self.delete_profile)
        actions = QHBoxLayout()
        actions.addWidget(add)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()

        self.error = description("")
        self.error.hide()
        self.empty_message = description("Try a softer color in the evening. Add a profile to choose when it starts and ends.")
        now = QTime.currentTime()
        self.preview_time = time_editor(now.hour() * 60 + now.minute())
        self.preview_time.timeChanged.connect(self.update_preview)
        self.preview_status = QLabel()
        self.preview_status.setWordWrap(True)
        self.preview_status.setTextFormat(Qt.TextFormat.PlainText)
        self.preview = ClockDisplay(preferences.appearance, display_scale=0.4)
        preview_form = QFormLayout()
        preview_form.addRow("Local &time", self.preview_time)

        profiles_panel, profiles_layout = panel()
        profiles_layout.addWidget(heading("Your profiles"))
        profiles_layout.addWidget(self.master)
        profiles_layout.addWidget(self.empty_message)
        profiles_layout.addWidget(self.profiles)
        profiles_layout.addLayout(actions)
        profiles_layout.addWidget(self.error)

        preview_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        preview_panel, preview_layout = panel()
        preview_layout.addWidget(heading("Try a time"))
        preview_layout.addWidget(description("See how your clock would look without changing the time on your computer."))
        preview_layout.addLayout(preview_form)
        preview_layout.addWidget(self.preview_status)
        preview_layout.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignHCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 6, 0)
        layout.setSpacing(10)
        layout.addWidget(heading("Daily schedule", large=True))
        layout.addWidget(profiles_panel)
        layout.addWidget(preview_panel)
        layout.addStretch()

        preferences.schedule_changed.connect(self.sync_schedule)
        preferences.appearance_changed.connect(self.update_preview)
        self.sync_schedule(preferences.schedule)

    def sync_schedule(self, schedule):
        current = self.profiles.currentRow()
        with QSignalBlocker(self.master), QSignalBlocker(self.profiles):
            self.master.setChecked(schedule.enabled)
            if self.profiles.count() != len(schedule.profiles):
                self.profiles.clear()
                for _ in schedule.profiles:
                    self.profiles.addItem(QListWidgetItem())
            for index, profile in enumerate(schedule.profiles):
                item = self.profiles.item(index)
                item.setText(
                    f"{profile.name}  {format_minute(profile.start)}–{format_minute(profile.end)}"
                )
                item.setCheckState(Qt.CheckState.Checked if profile.enabled else Qt.CheckState.Unchecked)
            if schedule.profiles:
                self.profiles.setCurrentRow(max(0, min(current, len(schedule.profiles) - 1)))
        self.empty_message.setVisible(not schedule.profiles)
        self.profiles.setVisible(bool(schedule.profiles))
        self.edit_button.setVisible(bool(schedule.profiles))
        self.delete_button.setVisible(bool(schedule.profiles))
        self.update_buttons(self.profiles.currentRow())
        self.update_preview()

    def update_buttons(self, row):
        self.edit_button.setEnabled(row >= 0)
        self.delete_button.setEnabled(row >= 0)

    def update_preview(self):
        # Preview the configured rules even while the live schedule is switched off.
        schedule = replace(self.preferences.schedule, enabled=True)
        minute = editor_minute(self.preview_time)
        profile = active_profile(schedule, minute)
        appearance = effective_appearance(self.preferences.appearance, profile)
        self.preview.apply_appearance(appearance)
        self.preview.set_clock_time(datetime.combine(date.today(), time(*divmod(minute, 60))))
        label = profile.name if profile else "Base appearance"
        if not self.preferences.schedule.enabled:
            label += " (live schedule off)"
        self.preview_status.setText(label)

    def show_error(self, error):
        self.error.setText(error)
        self.error.setVisible(bool(error))

    def save_schedule(self, schedule):
        error = self.preferences.change_schedule(schedule)
        if error:
            self.sync_schedule(self.preferences.schedule)
        self.show_error(error)
        return error

    def toggle_schedule(self, checked):
        self.save_schedule(replace(self.preferences.schedule, enabled=checked))

    def toggle_profile(self, item):
        index = self.profiles.row(item)
        profile = self.preferences.schedule.profiles[index]
        self.replace_profile(index, replace(profile, enabled=item.checkState() == Qt.CheckState.Checked))

    def add_profile(self):
        editor = ProfileEditor(self, Profile("", 18 * 60, 22 * 60),
                               lambda profile: self.replace_profile(None, profile),
                               self.preferences.appearance)
        if editor.exec() == QDialog.DialogCode.Accepted:
            self.profiles.setCurrentRow(self.profiles.count() - 1)

    def edit_profile(self):
        index = self.profiles.currentRow()
        if index >= 0:
            editor = ProfileEditor(self, self.preferences.schedule.profiles[index],
                                   lambda profile: self.replace_profile(index, profile),
                                   self.preferences.appearance)
            editor.exec()

    def delete_profile(self):
        index = self.profiles.currentRow()
        if index >= 0:
            schedule = self.preferences.schedule
            profiles = schedule.profiles[:index] + schedule.profiles[index + 1:]
            self.save_schedule(replace(schedule, profiles=profiles))

    def replace_profile(self, index, profile):
        schedule = self.preferences.schedule
        profiles = list(schedule.profiles)
        if index is None:
            profiles.append(profile)
        else:
            profiles[index] = profile
        return self.save_schedule(replace(schedule, profiles=tuple(profiles)))
