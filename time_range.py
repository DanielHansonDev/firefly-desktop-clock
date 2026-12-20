"""Two keyboard-accessible handles on a shared 24-hour timeline."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from choice_controls import JumpSlider
from scheduler import MINUTES_PER_DAY, format_minute


class TimelineRuler(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setFixedHeight(31)

    def paintEvent(self, event):
        painter = QPainter(self)
        _, groove, handle = self.editor.start_slider.track_geometry()
        left = groove.left() + handle.width() / 2
        width = max(1, groove.width() - handle.width())
        palette = self.palette()
        painter.fillRect(QRectF(left, 7, width, 4), palette.color(QPalette.ColorRole.Mid))
        start, end = self.editor.values()
        ranges = ((start, end),) if end >= start else ((start, MINUTES_PER_DAY), (0, end))
        for first, last in ranges:
            painter.fillRect(
                QRectF(left + width * first / MINUTES_PER_DAY, 7,
                       width * (last - first) / MINUTES_PER_DAY, 4),
                palette.color(QPalette.ColorRole.Highlight),
            )
        painter.setPen(palette.color(QPalette.ColorRole.Text))
        for minute in range(0, MINUTES_PER_DAY + 1, 360):
            x = left + width * minute / MINUTES_PER_DAY
            label = format_minute(minute)
            text_width = painter.fontMetrics().horizontalAdvance(label)
            text_left = max(0, min(self.width() - text_width, round(x - text_width / 2)))
            painter.drawLine(round(x), 12, round(x), 15)
            painter.drawText(text_left, 16 + painter.fontMetrics().ascent(), label)


class TimeRangeEditor(QWidget):
    def __init__(self, start, end):
        super().__init__()
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.start_slider = JumpSlider("Start time", 0, MINUTES_PER_DAY - 1, 15)
        self.end_slider = JumpSlider("End time", 0, MINUTES_PER_DAY - 1, 15)
        self.start_slider.setValue(start)
        self.end_slider.setValue(end)
        self.start_value = QLabel()
        self.end_value = QLabel()
        self.next_day = QLabel()
        self.ruler = TimelineRuler(self)

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(2)
        for row, text, slider, readout in (
            (0, "S&tart", self.start_slider, self.start_value),
            (2, "&End", self.end_slider, self.end_value),
        ):
            label = QLabel(text)
            label.setBuddy(slider)
            readout.setMinimumWidth(readout.fontMetrics().horizontalAdvance("00:00"))
            layout.addWidget(label, row, 0)
            layout.addWidget(slider, row, 1)
            layout.addWidget(readout, row, 2)
            slider.valueChanged.connect(self.refresh)
        layout.addWidget(self.ruler, 1, 1)
        layout.addWidget(self.next_day, 3, 1, 1, 2)
        layout.setColumnStretch(1, 1)
        self.refresh()

    def values(self):
        return self.start_slider.value(), self.end_slider.value()

    def refresh(self):
        start, end = self.values()
        for slider, label, minute in (
            (self.start_slider, self.start_value, start),
            (self.end_slider, self.end_value, end),
        ):
            text = format_minute(minute)
            label.setText(text)
            slider.setAccessibleDescription(
                f"{text}. Arrows adjust by one minute. Page keys adjust by 15 minutes."
            )
        self.next_day.setText("Ends the next day" if end < start else "")
        self.ruler.update()
