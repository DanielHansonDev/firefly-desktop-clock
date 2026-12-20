"""The saved looks page, with explicit import and overwrite actions."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QGridLayout, QHBoxLayout, QInputDialog, QMenu, QMessageBox,
    QPushButton, QVBoxLayout, QWidget,
)

from settings_widgets import LookButton, description
from themes import MAX_THEMES, Library, clean_name, export_theme, import_theme


FILTER = "Clock themes (*.clocktheme)"


class ThemeGallery(QWidget):
    apply_requested = Signal(object)
    saved = Signal()

    def __init__(self, prefs):
        super().__init__()
        self.prefs = prefs
        self.library = Library(Path(prefs.path).with_name("themes.json"))
        self.cards = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        actions = QHBoxLayout()
        self.save_button = QPushButton("Save current look")
        self.save_button.setObjectName("primary")
        self.save_button.clicked.connect(self.save_current)
        self.import_button = QPushButton("Import theme…")
        self.import_button.clicked.connect(self.load_file)
        actions.addWidget(self.save_button)
        actions.addWidget(self.import_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.hint = description("")
        layout.addWidget(self.hint)
        self.grid = QGridLayout()
        self.grid.setSpacing(9)
        for col in range(3):
            self.grid.setColumnStretch(col, 1)
        layout.addLayout(self.grid)
        if self.library.error:
            self.save_button.setDisabled(True)
            self.import_button.setDisabled(True)
        self.refresh()

    def refresh(self):
        for card in self.cards.values():
            self.grid.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.cards.clear()
        self.hint.setText(self.library.error or (
            "Click a look to apply it. Use ••• to edit or share it." if self.library.items else
            "Save the look above to use it again, or import a theme from a friend."))
        for i, (name, appearance) in enumerate(self.library.items.items()):
            card = LookButton(name, appearance)
            self.cards[name] = card
            card.clicked.connect(lambda checked, a=appearance: self.apply_requested.emit(a))
            card.more.clicked.connect(lambda checked, n=name: self.options(n))
            self.grid.addWidget(card, i // 3, i % 3)
        self.sync(self.prefs.appearance)

    def sync(self, appearance):
        for name, card in self.cards.items():
            card.setChecked(self.library.items[name] == appearance)

    def change(self, **changes):
        try:
            self.library.change(**changes)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Could not save themes", str(error))
            return False
        self.refresh()
        self.saved.emit()
        return True

    def ask_name(self, title, appearance, suggestion="", old=None):
        while True:
            name, ok = QInputDialog.getText(self.window(), title, "Theme name", text=suggestion)
            if not ok:
                return
            try:
                name = clean_name(name)
            except ValueError as error:
                QMessageBox.warning(self.window(), title, str(error))
                continue
            if self.change(old=old, name=name, appearance=appearance):
                return
            if self.library.error or len(self.library.items) >= MAX_THEMES:
                return
            suggestion = name

    def save_current(self):
        self.ask_name("Save as theme", self.prefs.appearance)

    def load_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import theme", "", FILTER)
        if not path:
            return
        try:
            name, appearance = import_theme(path)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Could not import theme", str(error))
            return
        self.ask_name("Import theme", appearance, name)

    def export(self, name):
        dialog = QFileDialog(self, "Export theme", "", FILTER)
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setDefaultSuffix("clocktheme")
        dialog.selectFile("My clock.clocktheme")
        if dialog.exec():
            path = Path(dialog.selectedFiles()[0])
            try:
                if path.suffix.lower() != ".clocktheme":
                    raise ValueError("Use a file name ending in .clocktheme.")
                export_theme(path, name, self.library.items[name])
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, "Could not export theme", str(error))

    def options(self, name):
        value = self.library.items[name]
        menu = QMenu(self)
        rename = menu.addAction("Rename…")
        copy = menu.addAction("Duplicate…")
        update = menu.addAction("Replace with current look…")
        menu.addSeparator()
        share = menu.addAction("Export theme…")
        menu.addSeparator()
        delete = menu.addAction("Delete…")
        button = self.cards[name].more
        action = menu.exec(button.mapToGlobal(button.rect().bottomLeft()))
        menu.deleteLater()
        if action == rename:
            self.ask_name("Rename theme", value, name, name)
        elif action == copy:
            self.ask_name("Duplicate theme", value, name[:43] + " copy")
        elif action == share:
            self.export(name)
        elif action in (update, delete):
            prompt = (f"Replace “{name}” with the look shown above?" if action == update
                      else f"Delete “{name}” from My themes? Your clock will stay as it is.")
            box = QMessageBox(self)
            box.setWindowTitle("Update theme" if action == update else "Delete theme")
            box.setTextFormat(Qt.PlainText)
            box.setText(prompt)
            box.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
            box.setDefaultButton(QMessageBox.Cancel)
            if box.exec() == QMessageBox.Yes:
                if action == update:
                    self.change(old=name, name=name, appearance=self.prefs.appearance)
                else:
                    self.change(old=name)
