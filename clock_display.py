"""Shared rendering for the floating clock and the schedule preview."""

from datetime import datetime
from math import ceil

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from configuration import BACKGROUNDS, DEFAULT_APPEARANCE, FOREGROUNDS
from display_styles import make_face


class ClockDisplay(QWidget):
    def __init__(self, appearance, parent=None, flags=Qt.WindowType.Widget, display_scale=1):
        super().__init__(parent, flags)
        self.display_scale = display_scale
        self.appearance = None
        self.display_time = datetime.now()
        self.time_text = ""
        self.apply_appearance(appearance)

    def apply_appearance(self, appearance):
        if appearance == self.appearance:
            return
        self.appearance = appearance
        self.foreground = QColor(FOREGROUNDS[appearance.foreground])
        self.background = QColor(BACKGROUNDS[appearance.background])
        self.face = make_face(appearance.style, appearance.use_24_hour, appearance.show_seconds)
        body_width = appearance.size - 2 * DEFAULT_APPEARANCE.padding
        full_width = body_width + 2 * appearance.padding
        ratio = self.display_scale
        self.face_scale = ratio * body_width / self.face.width
        self.padding = ratio * appearance.padding
        self.setFixedSize(
            round(full_width * ratio),
            ceil(self.face.height * self.face_scale + 2 * self.padding),
        )
        self.set_clock_time(self.display_time)
        self.update()

    def set_clock_time(self, now):
        self.display_time = now
        hour = now.hour if self.appearance.use_24_hour else (now.hour % 12 or 12)
        current = f"{hour:02d}:{now.minute:02d}"
        if self.appearance.show_seconds:
            current += f":{now.second:02d}"
        if not self.appearance.use_24_hour:
            current += " AM" if now.hour < 12 else " PM"
        if current != self.time_text:
            self.time_text = current
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.background)
        painter.translate(self.padding, self.padding)
        painter.scale(self.face_scale, self.face_scale)
        self.face.draw(painter, self.time_text, self.foreground)
