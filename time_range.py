"""Two keyboard-accessible handles on a shared 24-hour timeline."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from choice_controls import JumpSlider
from scheduler import MINUTES_PER_DAY, format_minute


class TimeSlider(JumpSlider):
    """Quarter-hour stops with one-minute precision on Ctrl-drag."""

    anchor = None

    def mousePressEvent(self, event):
        self.anchor = None
        if event.button() == Qt.LeftButton and event.modifiers() & Qt.ControlModifier:
            if self.track_geometry()[2].contains(event.position().toPoint()):
                self.anchor = event.position().x(), self.value()
        super().mousePressEvent(event)

    def update_from_pointer(self, x, modifiers=Qt.NoModifier):
        raw = self.pointer_value(x)
        if modifiers & Qt.ControlModifier:
            if self.anchor is None:
                self.anchor = x, raw
            origin, minute = self.anchor
            value = minute + round(x - origin)
        else:
            self.anchor = None
            value = min(1425, round(raw / 15) * 15)
        self.setSliderPosition(value)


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
            label = format_minute(minute, self.editor.use_24_hour, tick=True)
            text_width = painter.fontMetrics().horizontalAdvance(label)
            text_left = max(0, min(self.width() - text_width, round(x - text_width / 2)))
            painter.drawLine(round(x), 12, round(x), 15)
            painter.drawText(text_left, 16 + painter.fontMetrics().ascent(), label)


class TimeRangeEditor(QWidget):
    def __init__(self, start, end, use_24_hour=True):
        super().__init__()
        self.use_24_hour = use_24_hour
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.start_slider = TimeSlider("Start time", 0, MINUTES_PER_DAY - 1, 15)
        self.end_slider = TimeSlider("End time", 0, MINUTES_PER_DAY - 1, 15)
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
            readout.setMinimumWidth(readout.fontMetrics().horizontalAdvance("00:00" if use_24_hour else "12:00 PM") + 4)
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
            text = format_minute(minute, self.use_24_hour)
            label.setText(text)
            slider.setAccessibleDescription(
                f"{text}. Arrows adjust by one minute. Page keys adjust by 15 minutes."
            )
        overnight = "Ends tomorrow. " if end < start else ""
        self.next_day.setWordWrap(True)
        self.next_day.setText(overnight + "Drag in 15-minute steps. Hold Ctrl for fine adjustments.")
        self.ruler.update()
