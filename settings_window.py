"""Live appearance controls and general clock actions."""

from dataclasses import replace
from datetime import datetime

from identity import APP_NAME
from theme_gallery import ThemeGallery
from PySide6.QtCore import QSignalBlocker, Qt, Signal, QTimer
from PySide6.QtGui import QFont, QColor, QPalette
from PySide6.QtWidgets import (
    QFontComboBox, QLabel, QSlider,
    QCheckBox, QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
    QPushButton, QScrollArea, QTabBar, QStackedWidget, QGridLayout, QVBoxLayout, QWidget,
)

from choice_controls import PixelSlider, SwatchPicker
from clock_display import ClockDisplay
from configuration import LIMITS, OPTIONS, PRESETS, styled, BACKGROUNDS, FOREGROUNDS, PADDING_RANGE, SIZE_RANGE
from display_styles import DISPLAY_STYLES
from schedule_window import ScheduleTab
from settings_widgets import Switch, description, heading, panel, Sky, LookButton, THEME


class SettingsWindow(QDialog):
    toggle_clock_requested = Signal()
    defaults_restored = Signal()

    def __init__(self, preferences, reset_position, startup=None):
        super().__init__()
        self.startup = startup
        self.standalone = False
        self.preferences = preferences
        self.reset_position = reset_position
        self.setWindowTitle(f"{APP_NAME} Settings")
        self.resize(674, 674)
        font = self.font()
        if font.pointSizeF() > 0:
            font.setPointSizeF(max(10.5, font.pointSizeF()))
        self.setFont(font)
        self.setMinimumSize(460, 420)
        palette = self.palette()
        for role, value in ((QPalette.Window, "#f6f7fc"), (QPalette.Base, "#ffffff"),
                            (QPalette.Text, "#252740"), (QPalette.WindowText, "#252740"),
                            (QPalette.ButtonText, "#252740"), (QPalette.Button, "#ffffff"),
                            (QPalette.Highlight, "#6450cf"), (QPalette.HighlightedText, "#ffffff")):
            palette.setColor(role, QColor(value))
        self.setPalette(palette)
        self.setStyleSheet(THEME)
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.tabs.setFocusPolicy(Qt.StrongFocus)
        self.pages = QStackedWidget()
        for title, page in (("&Appearance", self.appearance_page()),
                            ("&Schedule", self.scroll_page(ScheduleTab(preferences, self.themes.library))),
                            ("&General", self.general_page())):
            self.tabs.addTab(title)
            self.pages.addWidget(page)
        self.tabs.currentChanged.connect(self.pages.setCurrentIndex)
        self.tabs.currentChanged.connect(self.sync_preview_timer)
        self.schedule_tab = self.pages.widget(1).widget()
        self.themes.saved.connect(self.schedule_tab.update_preview)
        self.themes.saved.connect(lambda: self.schedule_tab.refresh_live(force=True))
        header = QHBoxLayout()
        header.addWidget(heading("Settings", large=True))
        header.addStretch()
        header.addWidget(self.tabs)

        self.message = description("")
        preferences.message_changed.connect(self.show_message)
        self.show_message(preferences.message)

        self.visibility_button = QPushButton("Hide clock")
        self.visibility_button.clicked.connect(self.toggle_clock_requested)
        self.close_button = QPushButton("Done")
        self.close_button.setObjectName("primary")
        self.close_button.clicked.connect(self.close)
        self.close_button.setAutoDefault(False)
        buttons = QHBoxLayout()
        buttons.addWidget(self.visibility_button)
        buttons.addStretch()
        hint = description("Changes save automatically")
        hint.setWordWrap(False)
        buttons.addWidget(hint)
        self.hint = hint
        buttons.addSpacing(6)
        buttons.addWidget(self.close_button)


        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        layout.addLayout(header)
        layout.addWidget(self.pages, stretch=1)
        layout.addWidget(self.message)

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
        content.setObjectName("page")
        area.setWidget(content)
        return area

    def appearance_page(self):
        self.sky = preview_panel = Sky()
        center = QVBoxLayout(preview_panel)
        center.setContentsMargins(10, 10, 10, 10)
        preview_panel.setMinimumHeight(148)
        self.preview = ClockDisplay(self.preferences.appearance, preview_panel, display_scale=.50)
        center.addWidget(self.preview, alignment=Qt.AlignCenter)
        self.schedule_hint = description("Your schedule can override this look.")
        self.schedule_hint.setAlignment(Qt.AlignCenter)
        self.schedule_hint.setStyleSheet("color:white; background:#272f67; border-radius:6px; padding:2px;")
        center.addWidget(self.schedule_hint, alignment=Qt.AlignCenter)
        self.schedule_hint.setVisible(self.preferences.schedule.enabled)
        self.preferences.schedule_changed.connect(lambda rules: self.schedule_hint.setVisible(rules.enabled))
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(lambda: self.preview.set_clock_time(datetime.now()))

        size = PixelSlider("Size", SIZE_RANGE, page_step=24)
        size.slider.setAccessibleDescription("Window width at default padding.")
        padding = PixelSlider("Padding", PADDING_RANGE, page_step=4)
        style = QComboBox()
        style.setAccessibleName("Display style")
        style.addItems(DISPLAY_STYLES)
        foreground = SwatchPicker(FOREGROUNDS, "Text color")
        background = SwatchPicker(BACKGROUNDS, "Background color")
        use_24_hour = Switch("Use 24-hour time")
        show_seconds = Switch("Show seconds")

        style_panel, style_layout = panel()
        style_layout.addWidget(heading("Clock face"))
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.themes = ThemeGallery(self.preferences)
        self.themes.apply_requested.connect(self.apply_look)
        self.themes.saved.connect(self.show_themes)
        self.looks = {}
        gallery = QWidget()
        grid = QGridLayout(gallery)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(9)
        for i, name in enumerate(PRESETS):
            button = LookButton(name)
            self.looks[name] = button
            button.clicked.connect(lambda checked, n=name: self.apply_preset(n))
            grid.addWidget(button, i//3, i%3)
        for i in range(3):
            grid.setColumnStretch(i, 1)
        form.addRow("Display st&yle", style)
        family = QFontComboBox()
        family.setAccessibleName("Font family")
        family.setFontFilters(QFontComboBox.ScalableFonts)
        family.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        family.setMinimumContentsLength(12)
        italic = QCheckBox("Italic")
        form.addRow("Font", family)
        combos = {}
        for key, values in OPTIONS.items():
            combos[key] = QComboBox()
            combos[key].setAccessibleName({"weight": "Font weight", "effect": "Text effect", "fill": "Background fill"}[key])
            combos[key].addItems(values)
        form.addRow("Weight", combos["weight"])
        form.addRow("", italic)
        form.addRow("Te&xt color", foreground)
        form.addRow("Text effect", combos["effect"])
        self.warning = description("")
        form.addRow(self.warning)

        form.addRow("&Padding", padding)
        style_layout.addLayout(form)

        surface, body = panel()
        body.addWidget(heading("Background"))
        paint = QFormLayout()
        paint.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        body.addLayout(paint)
        accent = SwatchPicker(BACKGROUNDS, "Gradient end")
        paint.addRow("Fill", combos["fill"])
        paint.addRow("Color", background)
        paint.addRow("Gradient end", accent)
        ranges = {}
        for key, limits in LIMITS.items():
            row = QHBoxLayout()
            slider = QSlider(Qt.Horizontal)
            slider.setAccessibleName(key.title())
            slider.setRange(*limits)
            ranges[key] = slider
            unit = "%" if key == "opacity" else " px"
            readout = QLabel()
            readout.setMinimumWidth(52)
            row.addWidget(slider)
            row.addWidget(readout)
            paint.addRow({"radius":"Corners", "opacity":"Opacity", "border":"Border"}[key], row)
            slider.valueChanged.connect(lambda v, label=readout, u=unit: label.setText(str(v)+u))
            slider.valueChanged.connect(lambda v, k=key: self.preview.apply_appearance(
                replace(self.preferences.appearance, **{k:v})))
            slider.sliderReleased.connect(lambda k=key, w=slider: self.change_appearance(k,w.value()))
            slider.valueChanged.connect(lambda v, k=key, w=slider:
                None if w.isSliderDown() else self.change_appearance(k,v))
            slider.readout = readout
            slider.unit = unit
        self.font_rows = (form, (family, combos["weight"], italic))
        self.paint_rows = (paint, background, accent)
        self.ranges = ranges

        time_panel, time_layout = panel()
        size_row = QHBoxLayout()
        size_row.addWidget(heading("Clock size"))
        size_row.addSpacing(14)
        size_row.addWidget(size, 1)
        time_layout.addLayout(size_row)
        time_controls = QHBoxLayout()
        time_controls.addWidget(use_24_hour)
        time_controls.addSpacing(20)
        time_controls.addWidget(show_seconds)
        time_controls.addStretch()
        time_layout.addLayout(time_controls)

        self.controls = {
            **{k: (w,w.setCurrentText,w.currentTextChanged) for k,w in combos.items()},
            "italic": (italic, italic.setChecked, italic.toggled),
            "accent": (accent, accent.set_value, accent.valueChanged),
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
        self.family = family
        family.currentFontChanged.connect(lambda f: self.change_appearance("family", f.family()))
        size.previewChanged.connect(
            lambda value: self.preview.apply_appearance(replace(self.preferences.appearance, size=value))
        )
        padding.previewChanged.connect(
            lambda value: self.preview.apply_appearance(replace(self.preferences.appearance, padding=value))
        )
        self.preferences.appearance_changed.connect(self.sync_appearance)
        self.sync_appearance(self.preferences.appearance)

        basic = QWidget()
        basic_layout = QVBoxLayout(basic)
        basic_layout.setContentsMargins(0, 0, 0, 0)
        basic_layout.setSpacing(12)
        self.gallery = gallery
        basic_layout.addWidget(gallery)
        basic_layout.addWidget(self.themes)
        self.themes.hide()
        basic_layout.addWidget(time_panel)
        basic_layout.addStretch()
        details = QWidget()
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.addWidget(style_panel)
        detail_layout.addWidget(surface)
        detail_layout.addStretch()
        self.modes = QStackedWidget()
        self.modes.addWidget(self.scroll_page(basic))
        self.modes.addWidget(self.scroll_page(details))
        outer = QWidget()
        stack = QVBoxLayout(outer)
        stack.setContentsMargins(0, 0, 0, 0)
        stack.setSpacing(10)
        stack.addWidget(preview_panel)
        toolbar = QHBoxLayout()
        self.collections = QTabBar()
        self.collections.setDrawBase(False)
        self.collections.setExpanding(False)
        self.collections.setUsesScrollButtons(False)
        self.collections.setStyleSheet("QTabBar::tab { padding: 8px 10px; }")
        self.collections.addTab("Built-in")
        self.collections.addTab("My themes")
        self.collections.setMinimumWidth(self.collections.fontMetrics().horizontalAdvance("Built-inMy themes") + 66)
        self.collections.currentChanged.connect(self.switch_collection)
        toolbar.addWidget(self.collections)
        self.mode_title = heading("Customize")
        self.mode_title.hide()
        self.save_theme = QPushButton("Save as theme")
        self.save_theme.clicked.connect(self.themes.save_current)
        self.save_theme.setEnabled(not self.themes.library.error)
        self.save_theme.hide()
        toolbar.addWidget(self.save_theme)
        toolbar.addWidget(self.mode_title)
        toolbar.addStretch()
        self.undo = QPushButton("Undo")
        self.undo.setVisible(False)
        self.undo.clicked.connect(self.undo_change)
        self.previous = None
        toolbar.addWidget(self.undo)
        self.customize = QPushButton("Customize  →")
        self.customize.setObjectName("link")
        self.customize.clicked.connect(self.toggle_details)
        toolbar.addWidget(self.customize)
        stack.addLayout(toolbar)
        stack.addWidget(self.modes, 1)
        return outer

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "hint"):
            self.hint.setVisible(self.width() >= 540)
            self.mode_title.setVisible(self.modes.currentIndex() == 1 and self.width() >= 600)
            self.sky.setMinimumHeight(max(86, min(148, self.height() - 510)))

    def sync_preview_timer(self):
        if self.isVisible() and self.tabs.currentIndex() == 0:
            self.preview.set_clock_time(datetime.now())
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self.sync_preview_timer()
        self.close_button.setFocus(Qt.OtherFocusReason)
        self.previous = None
        self.undo.hide()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def switch_collection(self, index):
        self.gallery.setVisible(index == 0)
        self.themes.setVisible(index == 1)
        self.modes.widget(0).verticalScrollBar().setValue(0)

    def show_themes(self):
        if self.modes.currentIndex():
            self.toggle_details()
        self.collections.setCurrentIndex(1)
        self.switch_collection(1)

    def toggle_details(self):
        details = self.modes.currentIndex() == 0
        self.modes.setCurrentIndex(int(details))
        self.modes.currentWidget().verticalScrollBar().setValue(0)
        self.collections.setVisible(not details)
        self.save_theme.setVisible(details)
        self.mode_title.setVisible(details and self.width() >= 600)
        self.customize.setText("←  Back to looks" if details else "Customize  →")

    def apply_preset(self, name):
        self.apply_look(styled(self.preferences.appearance, name))

    def apply_look(self, new):
        prefs = self.preferences
        current = prefs.appearance
        if new != current and prefs.save(new, prefs.position):
            self.previous = current
            self.undo.show()
        self.sync_appearance(prefs.appearance)

    def undo_change(self):
        if self.previous and self.preferences.save(self.previous, self.preferences.position):
            self.previous = None
            self.undo.hide()

    def general_page(self):
        position_panel, position_layout = panel()
        position_layout.addWidget(heading("Clock position"))
        position_layout.addWidget(description("Drag the clock anywhere. Reset it to the top right of your main screen."))
        reset = QPushButton("Reset position")
        reset.clicked.connect(self.reset_position)
        self.position_layout, self.reset_button = position_layout, reset
        position_layout.addWidget(reset, alignment=Qt.AlignLeft)

        defaults_panel, defaults_layout = panel()
        defaults_layout.addWidget(heading("Start over"))
        defaults_layout.addWidget(description("Restore the original look and position. Your schedule stays the same."))
        restore = QPushButton("Restore defaults")
        restore.clicked.connect(self.restore_defaults)
        defaults_layout.addWidget(restore, alignment=Qt.AlignmentFlag.AlignLeft)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 6, 0)
        layout.setSpacing(10)
        layout.addWidget(heading("General settings", large=True))
        layout.addWidget(position_panel)
        self.general_layout = layout
        layout.addWidget(defaults_panel)
        if self.startup is not None:
            login_panel, login_layout = panel()
            login_layout.addWidget(heading("Startup"))
            self.start_at_login = Switch("Launch at login")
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
        self.themes.sync(appearance)
        for name, button in self.looks.items():
            button.setChecked(appearance == styled(appearance, name))
        for key, (widget, setter, _) in self.controls.items():
            with QSignalBlocker(widget):
                setter(getattr(appearance, key))
        with QSignalBlocker(self.family):
            self.family.setCurrentFont(QFont(appearance.family))
        for key, slider in self.ranges.items():
            with QSignalBlocker(slider):
                slider.setValue(getattr(appearance,key))
                slider.readout.setText(str(slider.value()) + slider.unit)
        form, rows = self.font_rows
        for field in rows:
            form.setRowVisible(field, appearance.style == "Installed font")
        paint, background, accent = self.paint_rows
        paint.setRowVisible(background, appearance.fill != "Transparent")
        paint.setRowVisible(accent, appearance.fill == "Gradient")
        self.ranges["opacity"].setEnabled(appearance.fill != "Transparent")
        self.preview.apply_appearance(appearance)
        colors = [self.preview.background]
        if appearance.fill == "Gradient":
            colors.append(QColor(BACKGROUNDS.get(appearance.accent, appearance.accent)))
        low = any(abs(c.lightness()-self.preview.foreground.lightness()) < 45 for c in colors)
        self.warning.setText("Low contrast. Try a different text color or an outline.")
        self.warning.setVisible(low and appearance.fill != "Transparent" and appearance.opacity > 0)

    def change_appearance(self, key, value):
        old = self.preferences.appearance
        if self.preferences.change_appearance(**{key: value}):
            if old != self.preferences.appearance:
                self.previous = old
                self.undo.show()
        else:
            self.sync_appearance(self.preferences.appearance)

    def show_message(self, message):
        self.message.setText(message)
        self.message.setVisible(bool(message))

    def restore_defaults(self):
        if self.preferences.restore_defaults():
            self.defaults_restored.emit()
            self.previous = None
            self.undo.hide()
            self.reset_position()
