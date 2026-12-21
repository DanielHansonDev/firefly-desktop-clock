"""Weekly schedule editing and an isolated visual preview."""

from dataclasses import asdict, replace
from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QRectF, QPointF, QDate, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QIcon, QPixmap
from PySide6.QtCore import QSignalBlocker, Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QGroupBox, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QDateEdit, QMenu, QSlider, QGridLayout, QScrollArea, QMessageBox, QVBoxLayout, QWidget,
)

from choice_controls import PixelSlider, SwatchPicker
from clock_display import ClockDisplay
from configuration import PRESETS, styled, schedule_error, BACKGROUNDS, FOREGROUNDS, PADDING_RANGE, SIZE_RANGE
from display_styles import DISPLAY_STYLES
from scheduler import EVERY_DAY, DAY_NAMES, day_label, next_change, profile_at
from scheduler import Overrides, Profile, active_profile, effective_appearance, format_minute
from settings_widgets import LookButton, Sky, Switch, description, heading, panel
from time_range import TimeRangeEditor


class RepeatDays(QWidget):
    def __init__(self, days):
        super().__init__()
        line = QHBoxLayout(self)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(4)
        self.buttons = []
        self.quick = QComboBox()
        self.quick.setAccessibleName("Repeat")
        self.quick.addItems(["Daily", "Weekdays", "Weekends", "Custom"])
        line.addWidget(self.quick)
        for i, name in enumerate(DAY_NAMES):
            button = QPushButton(name)
            button.setAccessibleName(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[i])
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.setFocusPolicy(Qt.TabFocus)
            button.setChecked(i in days)
            button.setStyleSheet("""
                QPushButton { padding: 6px 3px; }
                QPushButton:unchecked:hover { background:#f4f5f8; border-color:#ced2e4; }
                QPushButton:checked { background:#6049c9; color:white; border-color:#6049c9; }
                QPushButton:focus { outline:none; border-bottom:3px solid #34344e; }
            """)
            self.buttons.append(button)
            line.addWidget(button, 1)
        self.groups = (EVERY_DAY, EVERY_DAY[:5], EVERY_DAY[5:])
        self.quick.activated.connect(self.select)
        for button in self.buttons:
            button.toggled.connect(self.sync)
        self.sync()

    def select(self, index):
        if index == 3:
            self.buttons[0].setFocus()
            return
        for i, button in enumerate(self.buttons):
            button.setChecked(i in self.groups[index])
        self.sync()

    def sync(self):
        days = self.days()
        self.quick.setCurrentIndex(self.groups.index(days) if days in self.groups else 3)

    def days(self):
        return tuple(i for i, button in enumerate(self.buttons) if button.isChecked())


class ProfileEditor(QDialog):
    def __init__(self, parent, profile, save_profile, base_appearance):
        super().__init__(parent)
        self.save_profile = save_profile
        self.setWindowTitle("Edit Schedule Profile" if profile.name else "Add Schedule Profile")
        self.name = QLineEdit(profile.name)
        self.name.setAccessibleName("Time slot name")
        self.name.setMaxLength(max(80, len(self.name.text())))
        self.name.setPlaceholderText("Evening")
        self.time_range = TimeRangeEditor(profile.start, profile.end, base_appearance.use_24_hour)
        self.enabled = QCheckBox("Enable this profile")
        self.enabled.setChecked(profile.enabled)

        form = QFormLayout()
        form.addRow("&Name", self.name)
        self.repeat = RepeatDays(profile.days)
        form.addRow(self.repeat)
        form.addRow(self.time_range)
        form.addRow(self.enabled)

        override_fields = QGroupBox("What changes during this time?")
        override_form = QFormLayout(override_fields)
        style = QComboBox()
        style.setAccessibleName("Scheduled display style")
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
            days=self.repeat.days(),
        )
        error = self.save_profile(profile)
        if error:
            self.error.setText(error)
            self.error.show()
        else:
            self.accept()


COLORS = ("#694fcb", "#148578", "#c65d45", "#3b75bb", "#ac4680", "#896030")


def color_at(i):
    return QColor(COLORS[i % len(COLORS)])


def local_minute():
    now = QTime.currentTime()
    return now.hour() * 60 + now.minute()


class DaySlider(QSlider):
    """Scrub through a planned day without changing the live clock."""

    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.setRange(0, 1439)
        self.setPageStep(15)
        self.setAccessibleName("Preview time")
        self.setStyleSheet("QSlider:horizontal { min-height: 70px; max-height: 70px; }")
        self.setFixedHeight(70)
        self.setCursor(Qt.PointingHandCursor)
        self.setLayoutDirection(Qt.LeftToRight)
        self.use_24_hour = True
        self.profiles = ()
        self.weekday = date.today().weekday()

    def seek(self, x):
        fraction = (x - 19) / max(1, self.width() - 38)
        self.setValue(1439 if fraction >= 1 else round(fraction * 288) * 5)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setSliderDown(True)
            self.seek(event.position().x())

    def mouseMoveEvent(self, event):
        if self.isSliderDown():
            self.seek(event.position().x())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.seek(event.position().x())
            self.setSliderDown(False)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        span = self.width() - 38

        def x(minute):
            return 19 + span * minute / 1440

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e5e7f4"))
        p.drawRoundedRect(QRectF(19, 11, span, 22), 6, 6)
        for index, profile in enumerate(self.profiles):
            if not profile.enabled:
                continue
            p.setBrush(color_at(index))
            for begin, end in profile.on_day(self.weekday):
                if begin < end:
                    p.drawRoundedRect(QRectF(x(begin), 11, max(1, x(end)-x(begin)), 22), 4, 4)
        for hour in range(0, 25, 3 if span > 460 else 6):
            pos = x(hour * 60)
            p.setPen(QColor("#777d99"))
            p.drawLine(QPointF(pos, 36), QPointF(pos, 40))
            p.setPen(QColor("#454862"))
            label = format_minute(hour*60, self.use_24_hour, tick=True)
            width = p.fontMetrics().horizontalAdvance(label) + 4
            left = max(0, min(self.width()-width, pos-width/2))
            p.drawText(QRectF(left, 42, width, 24), Qt.AlignCenter, label)
        pos = x(self.value())
        p.setPen(QPen(QColor("#282247"), 2))
        p.setBrush(Qt.white)
        p.drawRoundedRect(QRectF(pos-5, 5, 10, 34), 5, 5)
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#654eca"), 1, Qt.DashLine))
            p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1), 6, 6)
        p.end()


class ThemeEditor(QDialog):
    def __init__(self, tab, index=None):
        super().__init__(tab)
        self.tab = tab
        self.index = index
        prefs = tab.preferences
        existing = prefs.schedule.profiles[index] if index is not None else None
        self.setWindowTitle("Edit time slot" if existing else "Add time slot")
        self.setMinimumWidth(440)
        self.resize(604, min(670, self.screen().availableGeometry().height()-90))
        body = QVBoxLayout(self)
        body.setContentsMargins(18, 14, 18, 14)
        body.addWidget(heading("Choose a look", large=True))
        body.addWidget(description("This saves a copy. Changes to your theme library won’t affect this time slot."))
        choices = QWidget()
        choices.setObjectName("page")
        grid = QGridLayout(choices)
        grid.setContentsMargins(0, 0, 4, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(choices)
        scroll.setMinimumHeight(116)
        body.addWidget(scroll, 1)
        self.options = []
        self.cards = []
        if existing:
            self.options.append(("Keep current", existing.theme, existing.overrides))
        for name, appearance in tab.library.items.items():
            self.options.append((name, name, Overrides(**asdict(appearance))))
        for name in PRESETS:
            look = styled(prefs.appearance, name)
            self.options.append((name, name, Overrides(**asdict(look))))
        for i, (label, theme, values) in enumerate(self.options):
            look = effective_appearance(prefs.appearance, Profile(label, 0, 1, overrides=values))
            card = LookButton(label, look, manage=False)
            card.clicked.connect(lambda checked, n=i: self.select(n))
            self.cards.append(card)
            grid.addWidget(card, i//3, i%3)
        self.name = QLineEdit(existing.name if existing else "")
        self.name.setAccessibleName("Optional label")
        self.name.setMaxLength(max(80, len(self.name.text())))
        self.name.setPlaceholderText("Optional label, for example Evening")
        body.addWidget(self.name)
        start = existing.start if existing else round(tab.timeline.value()/15)*15 % 1440
        end = existing.end if existing else (start+180) % 1440
        self.time_range = TimeRangeEditor(start, end, prefs.appearance.use_24_hour)
        self.repeat = RepeatDays(existing.days if existing else EVERY_DAY)
        body.addWidget(self.repeat)
        body.addWidget(self.time_range)
        self.enabled = Switch("Use this time slot")
        self.enabled.setChecked(existing is None or existing.enabled)
        body.addWidget(self.enabled)
        self.error = description("")
        self.error.setStyleSheet("color:#a52b48")
        body.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.save = buttons.button(QDialogButtonBox.Save)
        self.save.setObjectName("primary")
        buttons.accepted.connect(self.submit)
        buttons.rejected.connect(self.reject)
        body.addWidget(buttons)
        self.name.textChanged.connect(self.check)
        for button in self.repeat.buttons:
            button.toggled.connect(self.check)
        self.selection_label = description("")
        body.insertWidget(3, self.selection_label)
        self.enabled.toggled.connect(self.check)
        for slider in (self.time_range.start_slider, self.time_range.end_slider):
            slider.valueChanged.connect(self.check)
        self.select(0)
        if index is None:
            custom = buttons.addButton("Individual settings…", QDialogButtonBox.ActionRole)
            custom.clicked.connect(self.add_custom)

    def add_custom(self):
        profile = replace(self.draft(), overrides=Overrides(), theme="",
                          name=self.name.text().strip())
        editor = ProfileEditor(self, profile, lambda p: self.tab.replace_profile(None, p),
                               self.tab.preferences.appearance)
        if editor.exec() == QDialog.Accepted:
            self.accept()
        editor.deleteLater()

    def select(self, index):
        self.choice = index
        label, theme, _ = self.options[index]
        self.selection_label.setText("Selected  ·  " + (theme or "Individual settings"))
        for i, button in enumerate(self.cards):
            button.setChecked(i == index)
        if self.index is not None:
            old = self.tab.preferences.schedule.profiles[self.index]
            if self.name.text() == old.theme:
                self.name.clear()
        self.check()

    def draft(self):
        _, theme, values = self.options[self.choice]
        return Profile(self.name.text().strip() or theme, *self.time_range.values(),
                       self.enabled.isChecked(), values, theme, self.repeat.days())

    def check(self):
        problem = schedule_error(self.tab.candidate(self.index, self.draft()),
                                 self.tab.preferences.appearance.use_24_hour)
        self.error.setText(problem)
        self.error.setVisible(bool(problem))
        self.save.setEnabled(not problem)

    def submit(self):
        problem = self.tab.replace_profile(self.index, self.draft())
        if problem:
            self.error.setText(problem)
            self.error.show()
        else:
            self.accept()


class ScheduleTab(QWidget):
    def __init__(self, preferences, library):
        super().__init__()
        self.preferences = preferences
        self.library = library
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 5, 0)
        page.setSpacing(7)
        header = QHBoxLayout()
        header.addWidget(heading("Weekly schedule", large=True))
        header.addStretch()
        self.master = Switch("Use schedule")
        self.master.toggled.connect(self.toggle_schedule)
        self.pause = QPushButton("Pause…")
        self.pause.clicked.connect(self.pause_menu)
        header.addWidget(self.pause)
        header.addWidget(self.master)
        page.addLayout(header)
        self.live = description("")
        self.live.setMinimumHeight(40)
        page.addWidget(self.live)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_live)
        self.timer.setInterval(1000)
        preview_panel, layout = panel()
        layout.setSpacing(5)
        self.preview = ClockDisplay(preferences.appearance, display_scale=.40)
        sky = Sky()
        sky.setMinimumHeight(84)
        center = QVBoxLayout(sky)
        center.addWidget(self.preview, alignment=Qt.AlignCenter)
        controls = QHBoxLayout()
        self.calendar = QDateEdit(QDate.currentDate())
        self.calendar.setCalendarPopup(True)
        self.calendar.setDisplayFormat("ddd, MMM d, yyyy")
        self.calendar.setAccessibleName("Preview date")
        self.calendar.dateChanged.connect(self.set_day)
        controls.addWidget(heading("Preview"))
        controls.addWidget(self.calendar)
        controls.addStretch()
        self.exceptions = QPushButton("Skip dates…")
        self.exceptions.clicked.connect(self.manage_dates)
        controls.addWidget(self.exceptions)
        layout.addLayout(controls)
        layout.addWidget(sky)
        row = QHBoxLayout()
        self.preview_status = heading("")
        self.preview_status.setTextFormat(Qt.PlainText)
        self.preview_status.setWordWrap(True)
        row.addWidget(self.preview_status, 1)
        now = QPushButton("Now")
        now.clicked.connect(self.jump_now)
        row.addWidget(now)
        layout.addLayout(row)
        self.timeline = DaySlider()
        self.timeline.setValue(local_minute())
        self.timeline.valueChanged.connect(self.scrub)
        layout.addWidget(self.timeline)
        self.tip = description("")
        layout.addWidget(self.tip)
        page.addWidget(preview_panel)

        slots_panel, slots = panel()
        slots.setSpacing(6)
        actions = QHBoxLayout()
        actions.addWidget(heading("Time slots"))
        actions.addStretch()
        self.add = QPushButton("+ Add time slot")
        self.add.setObjectName("primary")
        self.add.clicked.connect(self.add_profile)
        actions.addWidget(self.add)
        slots.addLayout(actions)
        self.empty = description("Choose a time above, then add a look. Outside your time slots, the clock uses its usual appearance.")
        slots.addWidget(self.empty)
        self.profiles = QListWidget()
        self.profiles.setAccessibleName("Weekly time slots")
        self.profiles.setMinimumHeight(50)
        self.profiles.setSpacing(1)
        self.profiles.setStyleSheet("QListWidget::item:selected { background:#e7e3ff; color:#352e68; }")
        self.profiles.itemChanged.connect(self.toggle_profile)
        self.profiles.itemDoubleClicked.connect(self.edit_profile)
        self.profiles.itemClicked.connect(lambda item: self.row_changed(self.profiles.row(item)))
        self.profiles.currentRowChanged.connect(self.update_actions)
        slots.addWidget(self.profiles)
        self.edit = QPushButton("Edit")
        self.edit.clicked.connect(self.edit_profile)
        self.advanced = QPushButton("Individual settings…")
        self.advanced.clicked.connect(self.edit_overrides)
        self.delete = QPushButton("Remove")
        self.delete.clicked.connect(self.delete_profile)
        actions.insertWidget(2, self.edit)
        actions.insertWidget(3, self.delete)
        slots.addWidget(self.advanced, alignment=Qt.AlignLeft)
        self.error = description("")
        self.error.setStyleSheet("color:#a52b48")
        self.error.hide()
        slots.addWidget(self.error)
        page.addWidget(slots_panel)
        page.addStretch()
        preferences.schedule_changed.connect(self.sync_schedule)
        preferences.appearance_changed.connect(self.refresh_format)
        self.sync_schedule(preferences.schedule)

    def showEvent(self, event):
        super().showEvent(event)
        self.jump_now()
        self.refresh_live(force=True)
        self.update_preview()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paused(self, now):
        until = self.preferences.schedule.pause_until
        return bool(until and datetime.fromisoformat(until) > now)

    def when_label(self, moment, now):
        day = moment.date()
        prefix = "" if day == now.date() else moment.strftime("%a %b %d, ")
        return prefix + format_minute(moment.hour*60 + moment.minute, self.preferences.appearance.use_24_hour)

    def refresh_live(self, force=False):
        now = datetime.now().replace(second=0, microsecond=0)
        if not force and now == getattr(self, "last_update", None):
            return
        self.last_update = now
        rules = self.preferences.schedule
        paused = self.paused(now)
        self.pause.setVisible(rules.enabled and bool(rules.profiles))
        self.pause.setText("Resume" if paused else "Pause…")
        usual = self.usual_name()
        current = profile_at(rules, now)
        live = (current.theme or current.name) if current else usual
        message = f"Now   ·   {live}"
        warning = bool(rules.profiles) and (not rules.enabled or paused)
        if warning:
            message = f"Scheduling paused   ·   {usual}"
            if paused and rules.enabled:
                message += "   ·   Resumes " + self.when_label(datetime.fromisoformat(rules.pause_until), now)
            else:
                message += "   ·   Turn on Use schedule to resume"
        else:
            if rules.enabled and now.date().isoformat() in rules.skipped:
                message += "   ·   Today is skipped"
            change = next_change(rules, now)
            if change:
                when, slot = change
                target = (slot.theme or slot.name) if slot else usual
                message += "     →     " + target + " at " + self.when_label(when, now)
            elif rules.profiles and not any(p.enabled for p in rules.profiles):
                message += "   ·   All time slots are off"
        self.live.setText(message)
        colors = ("#fff0d5", "#834100") if warning else ("#e9e5ff", "#41308a")
        self.live.setStyleSheet(f"background:{colors[0]}; color:{colors[1]}; padding:8px; border-radius:9px; font-weight:bold;")
        if getattr(self, "follow_today", True) and self.calendar.date().toPython() != now.date():
            self.calendar.setDate(QDate.currentDate())

    def pause_menu(self):
        now = datetime.now()
        if self.paused(now):
            self.pause_to(None)
            return
        menu = QMenu(self)
        hour = menu.addAction("For one hour")
        tomorrow = menu.addAction("Until midnight")
        action = menu.exec(self.pause.mapToGlobal(self.pause.rect().bottomLeft()))
        menu.deleteLater()
        if action == hour:
            self.pause_to(now + timedelta(hours=1))
        elif action == tomorrow:
            self.pause_to(datetime.combine(now.date()+timedelta(days=1), time.min))

    def pause_to(self, when):
        until = when.isoformat(timespec="minutes") if when else ""
        self.save_schedule(replace(self.preferences.schedule, pause_until=until))

    def manage_dates(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Skip dates")
        dialog.resize(410, 340)
        layout = QVBoxLayout(dialog)
        layout.addWidget(heading("Use your usual look all day"))
        layout.addWidget(description("Each date is skipped once, from midnight to midnight, including overnight slots."))
        picker = QDateEdit(self.calendar.date())
        picker.setAccessibleName("Date to skip")
        picker.setCalendarPopup(True)
        picker.setDisplayFormat("ddd, MMM d, yyyy")
        line = QHBoxLayout()
        line.addWidget(picker, 1)
        add = QPushButton("Add date")
        line.addWidget(add)
        layout.addLayout(line)
        dates = QListWidget()
        dates.setAccessibleName("Skipped dates")
        dates.addItems(sorted(self.preferences.schedule.skipped))
        layout.addWidget(dates)
        remove = QPushButton("Remove selected date")
        layout.addWidget(remove)
        def add_date():
            value = picker.date().toPython().isoformat()
            if not dates.findItems(value, Qt.MatchExactly):
                dates.addItem(value)
                dates.sortItems()
        add.clicked.connect(add_date)
        remove.clicked.connect(lambda: dates.takeItem(dates.currentRow()))
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.Accepted:
            skipped = tuple(dates.item(i).text() for i in range(dates.count()))
            self.save_schedule(replace(self.preferences.schedule, skipped=skipped))
        self.jump_now()
        dialog.deleteLater()

    def set_day(self):
        day = self.calendar.date().toPython()
        self.follow_today = day == date.today()
        self.timeline.weekday = day.weekday()
        rules = self.preferences.schedule
        self.timeline.profiles = () if day.isoformat() in rules.skipped else rules.profiles
        self.timeline.update()
        self.update_preview()

    def scrub(self):
        schedule = replace(self.preferences.schedule, enabled=True, pause_until="")
        profile = active_profile(schedule, self.timeline.value(), self.calendar.date().toPython())
        if profile:
            with QSignalBlocker(self.profiles):
                self.profiles.setCurrentRow(schedule.profiles.index(profile))
            self.advanced.setVisible(not profile.theme)
        self.update_preview()

    def jump_now(self):
        self.calendar.setDate(QDate.currentDate())
        self.timeline.setValue(local_minute())

    def update_actions(self, row):
        self.advanced.setVisible(row >= 0 and not self.preferences.schedule.profiles[row].theme)

    def row_changed(self, row):
        if row < 0:
            return
        profile = self.preferences.schedule.profiles[row]
        day = self.calendar.date().toPython()
        if day.weekday() not in profile.days:
            offset = min((d-day.weekday()) % 7 for d in profile.days)
            self.calendar.setDate(self.calendar.date().addDays(offset))
        with QSignalBlocker(self.timeline):
            self.timeline.setValue(profile.start)
        self.update_preview()

    def refresh_format(self, appearance):
        self.refresh_live(force=True)
        if self.timeline.use_24_hour != appearance.use_24_hour:
            self.sync_schedule(self.preferences.schedule)
        else:
            self.update_preview()

    def sync_schedule(self, schedule):
        self.timeline.use_24_hour = self.preferences.appearance.use_24_hour
        current = self.profiles.currentRow()
        with QSignalBlocker(self.master), QSignalBlocker(self.profiles):
            self.master.setChecked(schedule.enabled)
            while self.profiles.count() > len(schedule.profiles):
                self.profiles.takeItem(self.profiles.count() - 1)
            for i, profile in enumerate(schedule.profiles):
                title = profile.name
                if profile.theme and profile.theme != title:
                    title += "  ·  " + profile.theme
                overnight = " (+1 day)" if profile.end < profile.start else ""
                start = format_minute(profile.start, self.timeline.use_24_hour)
                end = format_minute(profile.end, self.timeline.use_24_hour)
                label = f"{start} – {end}{overnight}     {title}   ·   {day_label(profile.days)}"
                dot = QPixmap(12,12)
                dot.fill(color_at(i) if profile.enabled else QColor("#b7b9c8"))
                item = self.profiles.item(i)
                if item is None:
                    item = QListWidgetItem(self.profiles)
                item.setText(label)
                item.setIcon(QIcon(dot))
                item.setCheckState(Qt.Checked if profile.enabled else Qt.Unchecked)
                item.setToolTip(label)
            if schedule.profiles:
                current = max(0, min(current, len(schedule.profiles)-1))
                self.profiles.setCurrentRow(current)
        for widget in (self.profiles, self.edit, self.delete):
            widget.setVisible(bool(schedule.profiles))
        row_height = max(24, self.profiles.sizeHintForRow(0) + 3)
        self.profiles.setFixedHeight(23 + row_height * min(4, len(schedule.profiles)))
        self.empty.setVisible(not schedule.profiles)
        self.advanced.setVisible(bool(schedule.profiles) and not schedule.profiles[current].theme)
        self.exceptions.setText(f"Skip dates ({len(schedule.skipped)})" if schedule.skipped else "Skip dates…")
        self.set_day()
        self.refresh_live(force=True)

    def usual_name(self):
        base = self.preferences.appearance
        for name, look in self.library.items.items():
            if look == base:
                return name
        for name, look in self.library.items.items():
            if replace(look, use_24_hour=base.use_24_hour, show_seconds=base.show_seconds,
                       size=base.size, padding=base.padding) == base:
                return name
        for name in PRESETS:
            if styled(base, name) == base:
                return name
        return "Custom"

    def update_preview(self):
        schedule = self.preferences.schedule
        minute = self.timeline.value()
        day = self.calendar.date().toPython()
        profile = active_profile(replace(schedule, enabled=True, pause_until=""), minute, day)
        self.preview.apply_appearance(effective_appearance(self.preferences.appearance, profile))
        self.preview.set_clock_time(datetime.combine(day, time(*divmod(minute, 60))))
        label = profile.name if profile else f"{self.usual_name()} (usual look)"
        stamp = format_minute(minute, self.timeline.use_24_hour)
        self.preview_status.setText(f"{stamp}   ·   {label}")
        self.timeline.setAccessibleDescription(f"{stamp}. {label}. Arrow keys move one minute.")
        self.tip.setText("Skipped date. Your usual look applies all day." if day.isoformat() in schedule.skipped
                         else "Drag to preview. Gray areas use your usual look.")
        self.refresh_live()

    def save_schedule(self, schedule):
        problem = self.preferences.change_schedule(schedule)
        if problem:
            self.sync_schedule(self.preferences.schedule)
        self.error.setText(problem)
        self.error.setVisible(bool(problem))
        return problem

    def toggle_schedule(self, checked):
        self.save_schedule(replace(self.preferences.schedule, enabled=checked, pause_until=""))

    def toggle_profile(self, item):
        row = self.profiles.row(item)
        profile = self.preferences.schedule.profiles[row]
        self.replace_profile(row, replace(profile, enabled=item.checkState() == Qt.Checked))

    def add_profile(self):
        editor = ThemeEditor(self)
        if editor.exec() == QDialog.Accepted:
            self.profiles.setCurrentRow(self.profiles.count()-1)
        self.jump_now()
        editor.deleteLater()

    def edit_profile(self):
        index = self.profiles.currentRow()
        if index >= 0:
            editor = ThemeEditor(self, index)
            editor.exec()
            self.jump_now()
            editor.deleteLater()

    def edit_overrides(self):
        index = self.profiles.currentRow()
        if index >= 0 and not self.preferences.schedule.profiles[index].theme:
            editor = ProfileEditor(self, self.preferences.schedule.profiles[index],
                                   lambda p: self.replace_profile(index, p), self.preferences.appearance)
            editor.exec()
            self.jump_now()
            editor.deleteLater()

    def delete_profile(self):
        index = self.profiles.currentRow()
        if index >= 0 and QMessageBox.question(self, "Remove time slot",
                "Remove the selected time slot? Your saved themes will stay in My themes.",
                QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) == QMessageBox.Yes:
            schedule = self.preferences.schedule
            profiles = schedule.profiles[:index] + schedule.profiles[index+1:]
            self.save_schedule(replace(schedule, profiles=profiles))

    def candidate(self, index, profile):
        schedule = self.preferences.schedule
        profiles = list(schedule.profiles)
        if index is None:
            profiles.append(profile)
        else:
            profiles[index] = profile
        first = profile.enabled and not any(p.enabled for p in schedule.profiles)
        return replace(schedule, profiles=tuple(profiles), enabled=schedule.enabled or first,
                       pause_until="" if first else schedule.pause_until)

    def replace_profile(self, index, profile):
        return self.save_schedule(self.candidate(index, profile))
