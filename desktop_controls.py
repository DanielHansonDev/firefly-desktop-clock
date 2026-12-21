"""Desktop placement and reversible session controls for the floating clock."""

from PySide6.QtCore import QObject, Qt, QSignalBlocker
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QPushButton

from settings_widgets import Switch, description, heading, panel
from shortcuts import register


class DesktopControls(QObject):
    def __init__(self, app, tray):
        super().__init__(tray)
        self.app, self.tray = app, tray
        self.clock, self.prefs = tray.clock, tray.preferences
        self.keys = None
        self.transparent = False
        self.before_game = None
        self.supported = app.platformName() in ("xcb", "windows")
        settings = tray.settings
        placement = settings.position_layout
        self.screens = QComboBox()
        self.screens.setAccessibleName("Move clock to monitor")
        move = QPushButton("Move here")
        move.clicked.connect(self.move_here)
        row = QHBoxLayout()
        row.addWidget(self.screens, 1)
        row.addWidget(move)
        row.addWidget(settings.reset_button)
        placement.addLayout(row)
        self.lock = Switch("Lock position")
        self.snap = Switch("Snap to screen edges")
        row = QHBoxLayout()
        row.addWidget(self.lock)
        row.addWidget(self.snap)
        placement.addLayout(row)
        self.lock.clicked.connect(self.save_placement)
        self.snap.clicked.connect(self.save_placement)
        self.prefs.placement_changed.connect(self.sync)
        tray.window_manager.recovery_timer.timeout.connect(self.refresh_screens)
        self.refresh_screens()

        box, layout = panel()
        settings.general_layout.insertWidget(2, box)
        layout.addWidget(heading("Gaming & shortcuts"))
        self.game = Switch("Gaming Mode")
        layout.addWidget(self.game)
        layout.addWidget(description("Keep the clock on top, lock it and pass clicks to the game. "
                                     "Switch off to return to your previous controls."))
        self.passthrough = Switch("Click through the clock")
        self.hotkeys = Switch("Global shortcuts")
        for toggle in (self.game, self.passthrough, self.hotkeys):
            toggle.clicked.connect(self.sync)
            toggle.setEnabled(self.supported)
        layout.addWidget(self.passthrough)
        layout.addWidget(self.hotkeys)
        layout.addWidget(description("Ctrl + Alt + Shift + C   ·   Show or hide     "
                                     "Ctrl + Alt + Shift + L   ·   Lock or unlock"))
        self.info = description("")
        layout.addWidget(self.info)
        self.restore = QPushButton("Unlock and show clock")
        layout.addWidget(self.restore, alignment=Qt.AlignLeft)
        self.restore.clicked.connect(self.recover)
        self.rescue = tray.menu.addAction("Unlock and show clock", self.recover)
        settings.defaults_restored.connect(self.clear_session)
        app.aboutToQuit.connect(self.release)
        self.sync()

    def refresh_screens(self):
        self.screens.clear()
        self.targets = self.app.screens()
        current = self.app.screenAt(self.clock.geometry().center())
        for i, screen in enumerate(self.targets):
            label = screen.name() or f"Monitor {i+1}"
            if screen == self.app.primaryScreen():
                label += "  ·  Main"
            self.screens.addItem(label)
            if screen == current:
                self.screens.setCurrentIndex(i)

    def move_here(self):
        index = self.screens.currentIndex()
        if index >= 0 and self.targets[index] in self.app.screens():
            self.tray.window_manager.move_to(self.targets[index])
            self.prefs.save_position(self.clock.pos())
            self.tray.show_clock()
        self.refresh_screens()

    def save_placement(self):
        locked = self.prefs.locked if self.game.isChecked() else self.lock.isChecked()
        self.prefs.save(self.prefs.appearance, self.prefs.position,
                        placement=(locked, self.snap.isChecked()))
        self.sync()

    def release(self):
        if self.keys:
            self.keys.close()
            self.keys = None

    def sync(self):
        gaming = self.game.isChecked()
        if gaming and self.before_game is None:
            self.before_game = (self.passthrough.isChecked(), self.hotkeys.isChecked())
            self.passthrough.setChecked(True)
            self.hotkeys.setChecked(True)
        elif not gaming and self.before_game is not None:
            self.passthrough.setChecked(self.before_game[0])
            self.hotkeys.setChecked(self.before_game[1])
            self.before_game = None
        for toggle, state in ((self.lock, gaming or self.prefs.locked), (self.snap, self.prefs.snap)):
            with QSignalBlocker(toggle):
                toggle.setChecked(state)
        self.lock.setEnabled(not gaming)
        for toggle in (self.hotkeys, self.passthrough):
            toggle.setEnabled(self.supported and not gaming)
        message = "Session only. Use the tray to unlock at any time."
        if not self.supported:
            message = "Gaming controls require Windows or Linux X11."
        elif gaming or self.hotkeys.isChecked():
            if not self.keys:
                try:
                    self.keys = register(self.app, (self.tray.toggle_clock, self.toggle_lock))
                except (OSError, AttributeError):
                    self.hotkeys.setChecked(False)
                    message = "Shortcuts unavailable. Use the tray to show or unlock the clock."
        else:
            self.release()
        self.info.setText(message)
        transparent = gaming or self.passthrough.isChecked()
        self.clock.locked = gaming or self.prefs.locked
        if self.clock.locked or transparent:
            self.clock.drag_offset = None
        if transparent != self.transparent:
            visible = self.clock.isVisible()
            position = self.clock.pos()
            if self.app.platformName() == "xcb":
                # QWidget.setWindowFlag remaps the clock and Muffin can drop
                # _NET_WM_STATE_ABOVE. Change only the native input region.
                self.clock.winId()
                self.clock.windowHandle().setFlag(Qt.WindowTransparentForInput, transparent)
            else:
                self.clock.setWindowFlag(Qt.WindowTransparentForInput, transparent)
                self.clock.move(position)
                if visible:
                    self.tray.show_clock()
            self.transparent = transparent
        active = self.clock.locked or transparent
        self.restore.setVisible(active)
        self.rescue.setVisible(active)

    def toggle_lock(self):
        if self.clock.locked or self.transparent:
            self.recover()
        else:
            self.lock.click()

    def clear_session(self):
        self.before_game = None
        for toggle in (self.game, self.passthrough, self.hotkeys):
            toggle.setChecked(False)
        self.sync()

    def recover(self):
        if self.before_game is not None:
            self.hotkeys.setChecked(self.before_game[1])
            self.before_game = None
        self.game.setChecked(False)
        self.passthrough.setChecked(False)
        self.lock.setChecked(False)
        self.save_placement()
        self.tray.show_clock()
