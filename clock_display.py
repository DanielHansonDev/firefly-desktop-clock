"""Shared rendering for the floating clock and the schedule preview."""

from datetime import datetime
from math import ceil

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QImage, QColor, QPainter, QPen, QLinearGradient
from PySide6.QtWidgets import QWidget

from configuration import BACKGROUNDS, DEFAULT_APPEARANCE, FOREGROUNDS
from display_styles import make_face


class ClockDisplay(QWidget):
    def __init__(self, appearance, parent=None, flags=Qt.WindowType.Widget, display_scale=1):
        super().__init__(parent, flags)
        if self.isWindow():
            self.setAttribute(Qt.WA_TranslucentBackground)
        self.display_scale = display_scale
        self.appearance = None
        self.display_time = datetime.now()
        self.time_text = ""
        self.apply_appearance(appearance)

    def apply_appearance(self, appearance):
        if appearance == self.appearance:
            return
        self.appearance = appearance
        self.foreground = QColor(FOREGROUNDS.get(appearance.foreground, appearance.foreground))
        self.background = QColor(BACKGROUNDS.get(appearance.background, appearance.background))
        self.face = make_face(appearance.style, appearance.use_24_hour, appearance.show_seconds, appearance)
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
            self.setAccessibleName(current)
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        a = self.appearance
        scale = self.display_scale
        painter.setRenderHint(QPainter.Antialiasing)
        pen_width = a.border * scale
        painter.setPen(QPen(self.foreground, pen_width) if a.border else Qt.NoPen)
        base = QColor(self.background)
        base.setAlphaF(a.opacity / 100)
        if a.fill == "Gradient":
            end = QColor(BACKGROUNDS.get(a.accent, a.accent))
            end.setAlpha(base.alpha())
            brush = QLinearGradient(0, 0, self.width(), self.height())
            brush.setColorAt(0, base)
            brush.setColorAt(1, end)
            painter.setBrush(brush)
        elif a.fill == "Solid":
            painter.setBrush(base)
        inset = pen_width / 2
        bounds = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        radius = min(a.radius * scale, bounds.height() / 2)
        painter.drawRoundedRect(bounds, radius, radius)

        # Fit the effect inside the original clock footprint even at zero padding.
        margin = max(0, (a.border + (4 if a.effect != "None" else 0)) * scale - self.padding)
        factor = max(0.1, 1 - 2 * margin / (self.face.height * self.face_scale))
        zoom = self.face_scale * factor
        painter.translate((self.width() - self.face.width * zoom) / 2,
                          (self.height() - self.face.height * zoom) / 2)
        painter.scale(zoom, zoom)

        def layer(dx, dy, color):
            painter.save()
            painter.translate(QPointF(dx * scale / zoom, dy * scale / zoom))
            self.face.draw(painter, self.time_text, color)
            painter.restore()

        if a.effect == "Shadow":
            layer(2, 3, QColor(0, 0, 0, 175))
        elif a.effect == "Outline":
            ink = QColor("black" if self.foreground.lightness() > 120 else "white")
            for dx, dy in ((1.5,0), (-1.5,0), (0,1.5), (0,-1.5),
                           (1,1), (-1,1), (1,-1), (-1,-1)):
                layer(dx, dy, ink)
        elif a.effect == "Glow":
            # Blur only a reduced copy. The full-resolution face stays sharp.
            key = (self.time_text, a, self.width(), self.height())
            if getattr(self, "_glow_key", None) != key:
                factor = max(1.0, 4 * scale)
                self._glow = QImage(ceil(self.width()/factor), ceil(self.height()/factor),
                                    QImage.Format_ARGB32_Premultiplied)
                self._glow.fill(Qt.transparent)
                halo = QPainter(self._glow)
                halo.setRenderHint(QPainter.Antialiasing)
                halo.setRenderHint(QPainter.TextAntialiasing)
                halo.scale(self._glow.width()/self.width(), self._glow.height()/self.height())
                halo.setWorldTransform(painter.worldTransform(), True)
                self.face.draw(halo, self.time_text, self.foreground)
                halo.end()
                self._glow_key = key
            painter.save()
            painter.resetTransform()
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.setOpacity(0.6)
            painter.drawImage(self.rect(), self._glow)
            painter.restore()
        self.face.draw(painter, self.time_text, self.foreground)
        painter.end()
