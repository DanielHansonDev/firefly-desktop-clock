"""Live appearance controls and general clock actions."""

from dataclasses import replace
from datetime import datetime

from identity import APP_NAME
from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
    QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

from choice_controls import PixelSlider, SwatchPicker
from clock_display import ClockDisplay
from configuration import BACKGROUNDS, FOREGROUNDS, PADDING_RANGE, SIZE_RANGE
from display_styles import DISPLAY_STYLES
from schedule_window import ScheduleTab
from settings_widgets import description, heading, panel


class SettingsWindow(QDialog):
    toggle_clock_requested = Signal()

    def __init__(self, preferences, reset_position, startup=None):
        super().__init__()
        self.startup = startup
        self.standalone = False
        self.preferences = preferences
        self.reset_position = reset_position
        self.setWindowTitle(f"{APP_NAME} Settings")
        self.resize(560, 610)
        self.setMinimumSize(410, 360)
        self.setStyleSheet(
            """
            QFrame#settingsPanel {
                background: palette(base);
                border: 1px solid palette(mid);
                border-radius: 7px;
            }
            """
        )

        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.tabBar().setStyleSheet("QTabBar::tab { padding: 7px 13px; }")
        tabs.addTab(self.appearance_page(), "&Appearance")
        tabs.addTab(self.scroll_page(ScheduleTab(preferences)), "&Schedule")
        tabs.addTab(self.general_page(), "&General")

        self.message = description("")
        preferences.message_changed.connect(self.show_message)
        self.show_message(preferences.message)

        self.visibility_button = QPushButton()
        self.visibility_button.clicked.connect(self.toggle_clock_requested)
        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.close)
        buttons = QHBoxLayout()
        buttons.addWidget(self.visibility_button)
        buttons.addStretch()
        buttons.addWidget(self.close_button)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        layout.addWidget(heading(APP_NAME, large=True))
        layout.addWidget(tabs, stretch=1)
        layout.addWidget(self.message)
        layout.addWidget(divider)
        layout.addLayout(buttons)

    def enable_standalone_controls(self, quit_action):
        self.standalone = True
        self.close_button.setText("Quit")
        self.close_button.clicked.disconnect(self.close)
        self.close_button.clicked.connect(quit_action.trigger)
        self.show_message("System tray unavailable. Minimize this window to keep access to controls.")

    def reject(self):
        if self.standalone:
            self.showMinimized()
        else:
            super().reject()

    def closeEvent(self, event):
        if self.standalone:
            event.ignore()
            self.showMinimized()
        else:
            super().closeEvent(event)

    @staticmethod
    def scroll_page(content):
        area = QScrollArea()
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidgetResizable(True)
        area.setWidget(content)
        return area

    def appearance_page(self):
        preview_panel, preview_layout = panel()
        preview_layout.addWidget(heading("Base appearance preview"))
        self.preview = ClockDisplay(self.preferences.appearance, display_scale=0.4)
        self.preview.set_clock_time(datetime(2000, 1, 1, 22, 8, 36))
        preview_space = QWidget()
        preview_space.setMinimumHeight(72)
        preview_center = QVBoxLayout(preview_space)
        preview_center.setContentsMargins(0, 0, 0, 0)
        preview_center.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(preview_space)
        preview_layout.addWidget(description("Used when no scheduled profile is active."))

        size = PixelSlider("Size", SIZE_RANGE, page_step=24)
        size.slider.setAccessibleDescription("Window width at default padding.")
        padding = PixelSlider("Padding", PADDING_RANGE, page_step=4)
        style = QComboBox()
        style.addItems(DISPLAY_STYLES)
        foreground = SwatchPicker(FOREGROUNDS, "Text color")
        background = SwatchPicker(BACKGROUNDS, "Background color")
        use_24_hour = QCheckBox("Use 24-hour time")
        show_seconds = QCheckBox("Show seconds")

        style_panel, style_layout = panel()
        style_layout.addWidget(heading("Clock face"))
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow("Display st&yle", style)
        form.addRow("Te&xt color", foreground)
        form.addRow("&Background", background)
        form.addRow("Si&ze", size)
        form.addRow("&Padding", padding)
        style_layout.addLayout(form)

        time_panel, time_layout = panel()
        time_layout.addWidget(heading("Time display"))
        time_controls = QHBoxLayout()
        time_controls.addWidget(use_24_hour)
        time_controls.addWidget(show_seconds)
        time_controls.addStretch()
        time_layout.addLayout(time_controls)

        self.controls = {
            "style": (style, style.setCurrentText, style.currentTextChanged),
            "size": (size, size.set_value, size.valueChanged),
            "padding": (padding, padding.set_value, padding.valueChanged),
            "foreground": (foreground, foreground.set_value, foreground.valueChanged),
            "background": (background, background.set_value, background.valueChanged),
            "use_24_hour": (use_24_hour, use_24_hour.setChecked, use_24_hour.toggled),
            "show_seconds": (show_seconds, show_seconds.setChecked, show_seconds.toggled),
        }
        for key, (_, _, changed) in self.controls.items():
            changed.connect(lambda value, key=key: self.change_appearance(key, value))
        size.previewChanged.connect(
            lambda value: self.preview.apply_appearance(replace(self.preferences.appearance, size=value))
        )
        padding.previewChanged.connect(
            lambda value: self.preview.apply_appearance(replace(self.preferences.appearance, padding=value))
        )
        self.preferences.appearance_changed.connect(self.sync_appearance)
        self.sync_appearance(self.preferences.appearance)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 6, 0)
        layout.setSpacing(10)
        layout.addWidget(preview_panel)
        layout.addWidget(style_panel)
        layout.addWidget(time_panel)
        layout.addStretch()
        return self.scroll_page(page)

    def general_page(self):
        position_panel, position_layout = panel()
        position_layout.addWidget(heading("Placement"))
        position_layout.addWidget(description("Move the clock back to the top-right of the primary display."))
        reset = QPushButton("Reset position")
        reset.clicked.connect(self.reset_position)
        position_layout.addWidget(reset, alignment=Qt.AlignmentFlag.AlignLeft)

        defaults_panel, defaults_layout = panel()
        defaults_layout.addWidget(heading("Defaults"))
        defaults_layout.addWidget(description("Reset base appearance and position. Scheduled profiles are kept."))
        restore = QPushButton("Restore defaults")
        restore.clicked.connect(self.restore_defaults)
        defaults_layout.addWidget(restore, alignment=Qt.AlignmentFlag.AlignLeft)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 6, 0)
        layout.setSpacing(10)
        layout.addWidget(position_panel)
        layout.addWidget(defaults_panel)
        if self.startup is not None:
            login_panel, login_layout = panel()
            login_layout.addWidget(heading("Startup"))
            self.start_at_login = QCheckBox("Launch at login")
            self.start_at_login.setChecked(self.startup.autostart_enabled())
            self.start_at_login.toggled.connect(self.change_autostart)
            self.autostart_message = description("")
            self.autostart_message.hide()
            login_layout.addWidget(self.start_at_login)
            login_layout.addWidget(self.autostart_message)
            layout.addWidget(login_panel)
        layout.addStretch()
        return self.scroll_page(page)

    def change_autostart(self, enabled):
        try:
            self.startup.set_autostart(enabled)
            self.autostart_message.hide()
        except OSError as error:
            with QSignalBlocker(self.start_at_login):
                self.start_at_login.setChecked(self.startup.autostart_enabled())
            self.autostart_message.setText(str(error))
            self.autostart_message.show()

    def sync_appearance(self, appearance):
        for key, (widget, setter, _) in self.controls.items():
            with QSignalBlocker(widget):
                setter(getattr(appearance, key))
        self.preview.apply_appearance(appearance)

    def change_appearance(self, key, value):
        if not self.preferences.change_appearance(**{key: value}):
            self.sync_appearance(self.preferences.appearance)

    def show_message(self, message):
        self.message.setText(message)
        self.message.setVisible(bool(message))

    def restore_defaults(self):
        if self.preferences.restore_defaults():
            self.reset_position()
