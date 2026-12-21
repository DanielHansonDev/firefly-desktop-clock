"""Built-in clock faces drawn into a fixed layout for each time format."""

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QStaticText


SEVEN_SEGMENT = "Seven-segment"
FONT_STYLES = {
    "Modern monospace": ("DejaVu Sans Mono", QFont.StyleHint.Monospace, QFont.Weight.Normal),
    "Bold sans-serif": ("DejaVu Sans", QFont.StyleHint.SansSerif, QFont.Weight.Bold),
    "Classic serif": ("DejaVu Serif", QFont.StyleHint.Serif, QFont.Weight.Normal),
    "Thin minimalist": ("DejaVu Sans", QFont.StyleHint.SansSerif, QFont.Weight.ExtraLight),
}
DISPLAY_STYLES = (SEVEN_SEGMENT, *FONT_STYLES, "Installed font")

SEGMENTS = (
    QRect(8, 0, 36, 7),
    QRect(45, 8, 7, 22),
    QRect(45, 38, 7, 22),
    QRect(8, 61, 36, 7),
    QRect(0, 38, 7, 22),
    QRect(0, 8, 7, 22),
    QRect(8, 30, 36, 7),
)
DIGITS = ("012345", "12", "01643", "01236", "5612",
          "05623", "056234", "012", "0123456", "012356")


class SegmentFace:
    height = 69

    def __init__(self, digit_count, separator_count, has_period):
        self.width = digit_count * 58 + separator_count * 19 + (30 if has_period else -6)
        self.period_font = QFont("Sans Serif")
        self.period_font.setPixelSize(17)
        self.period_font.setBold(True)

    def draw(self, painter, text, foreground):
        time_digits, _, period = text.partition(" ")
        x = 0
        for character in time_digits:
            if character == ":":
                for y in (20, 43):
                    painter.fillRect(x + 3, y, 7, 7, foreground)
                x += 19
                continue
            for segment in DIGITS[int(character)]:
                painter.fillRect(SEGMENTS[int(segment)].translated(x, 0), foreground)
            x += 58

        if period:
            painter.setFont(self.period_font)
            painter.setPen(foreground)
            painter.drawText(
                QRect(x + 1, 44, 29, 24), Qt.AlignmentFlag.AlignCenter, period
            )


class FontFace:
    def __init__(self, style, digit_count, separator_count, has_period, appearance):
        if style == "Installed font":
            family = appearance.family
            hint = QFont.StyleHint.AnyStyle
            weight = QFont.Weight[appearance.weight.replace("Regular", "Normal")]
        else:
            family, hint, weight = FONT_STYLES[style]
        self.font = QFont(family)
        self.font.setStyleHint(hint)
        self.font.setWeight(weight)
        self.font.setItalic(style == "Installed font" and appearance.italic)
        self.font.setPixelSize(72)
        self.period_font = QFont(self.font)
        self.period_font.setPixelSize(25)

        metrics = QFontMetricsF(self.font)
        period_metrics = QFontMetricsF(self.period_font)
        self.ascent = metrics.ascent()
        self.period_ascent = period_metrics.ascent()
        self.glyphs = {ch: QStaticText(ch) for ch in (*"0123456789:", "AM", "PM")}
        self.bounds = {glyph: metrics.tightBoundingRect(glyph) for glyph in "0123456789:"}
        self.period_bounds = {label: period_metrics.tightBoundingRect(label)
                              for label in ("AM", "PM")}

        self.digit_width = max(box.width() for glyph, box in self.bounds.items()
                               if glyph != ":") + 4
        self.separator_width = self.bounds[":"].width() + 8
        self.period_width = max(box.width() for box in self.period_bounds.values()) + 4
        self.period_gap = 6
        self.baseline = 1 - min(box.top() for box in self.bounds.values())
        self.ink_bottom = self.baseline + max(box.bottom() for box in self.bounds.values())

        self.width = digit_count * self.digit_width + separator_count * self.separator_width
        if has_period:
            self.width += self.period_gap + self.period_width
        self.height = self.ink_bottom + 1

    def draw(self, painter, text, foreground):
        time_digits, _, period = text.partition(" ")
        painter.setFont(self.font)
        painter.setPen(foreground)
        x = 0
        for glyph in time_digits:
            cell_width = self.separator_width if glyph == ":" else self.digit_width
            ink = self.bounds[glyph]
            glyph_x = x + (cell_width - ink.width()) / 2 - ink.left()
            painter.drawStaticText(QPointF(glyph_x, self.baseline - self.ascent), self.glyphs[glyph])
            x += cell_width

        if period:
            painter.setFont(self.period_font)
            ink = self.period_bounds[period]
            period_x = x + self.period_gap + (self.period_width - ink.width()) / 2 - ink.left()
            painter.drawStaticText(QPointF(period_x, self.ink_bottom - ink.bottom() - self.period_ascent), self.glyphs[period])


def make_face(style, use_24_hour, show_seconds, appearance):
    digit_count = 6 if show_seconds else 4
    separator_count = 2 if show_seconds else 1
    has_period = not use_24_hour
    if style == SEVEN_SEGMENT:
        return SegmentFace(digit_count, separator_count, has_period)
    return FontFace(style, digit_count, separator_count, has_period, appearance)
