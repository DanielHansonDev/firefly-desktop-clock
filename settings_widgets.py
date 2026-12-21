"""Shared layout and typography for clock settings."""

from datetime import datetime
from random import Random

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRegion,
)
from PySide6.QtWidgets import QCheckBox, QFrame, QLabel, QPushButton, QVBoxLayout

from clock_display import ClockDisplay
from configuration import DEFAULT_APPEARANCE, styled


def panel():
    frame = QFrame()
    frame.setObjectName("settingsPanel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(9)
    return frame, layout


def heading(text, large=False):
    label = QLabel(text)
    label.setObjectName("title" if large else "section")
    font = label.font()
    font.setBold(True)
    if large and font.pointSizeF() > 0:
        font.setPointSizeF(font.pointSizeF() + 4)
    label.setFont(font)
    return label


def description(text):
    label = QLabel(text)
    label.setObjectName("note")
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


THEME = """
QDialog, QWidget#page, QTabWidget::pane, QScrollArea { background: #f6f7fc; border: none; }
QLabel, QGroupBox { color: #252740; background: transparent; }
QLabel#note { color: #62677e; }
QLabel#title { font-size: 21px; font-weight: 700; }
QLabel#section { font-size: 16px; font-weight: 650; }
QTabBar { color: #61657b; }
QComboBox::drop-down { width:26px; }
QTabBar::tab { color: #61657b; padding: 8px 15px; border-radius: 10px; margin-left: 3px; }
QTabBar::tab:selected { background: #e7e3ff; color: #4836ad; font-weight: bold; }
QTabBar::tab:!selected:hover { background: #e8ebf5; }
QFrame#settingsPanel, QGroupBox { background: white; border: 1px solid #dfe2ef; border-radius: 14px; }
QGroupBox { margin-top: 12px; padding-top: 14px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; }
QPushButton, QComboBox, QTimeEdit, QLineEdit, QListWidget {
 background: white; color: #34344e; border: 1px solid #ced2e4; border-radius: 8px;
 padding: 7px 11px;
}
QComboBox QAbstractItemView { background: white; color: #252740; selection-background-color:#6551ca; selection-color:white; }
QComboBox QLineEdit { border:none; padding:0; }
QPushButton:hover, QComboBox:hover { background: #f1efff; border-color: #8976e5; }
QPushButton:disabled { color:#999bb0; background:#eceef5; }
QPushButton#primary { background: #5944c4; border-color: #5944c4; color: white; font-weight:bold; padding: 7px 22px; }
QPushButton#primary:hover { background: #4832b3; }
QPushButton#link { border: none; color: #513abc; background: transparent; font-weight: bold; }
QPushButton#link:hover { background: #e8e5ff; }
QPushButton:focus, QComboBox:focus, QTimeEdit:focus, QLineEdit:focus, QCheckBox:focus, QSlider:focus {
 outline: 2px solid #8271ed; outline-offset: -2px;
}
QCheckBox { spacing: 7px; padding: 4px; color: #252740; }
QSlider::groove:horizontal { background: #e3e4f1; height: 6px; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #735ddd; border-radius: 3px; }
QSlider::handle:horizontal { width: 14px; margin: -6px 0; background: white; border: 2px solid #654fcd; border-radius: 9px; }
QSlider:horizontal { min-height:24px; }
QScrollBar:vertical { background:transparent; width: 9px; }
QScrollBar::handle:vertical { background:#c9cbe0; border-radius:4px; min-height:32px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; }
"""


class Sky(QFrame):
    """A fixed landscape behind the real preview makes transparency visible."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 16, 16)
        p.setClipPath(path)
        sky = QLinearGradient(0, 0, 0, h)
        for stop, color in ((0,"#181c4b"), (.55,"#5854ac"), (1,"#f4acac")):
            sky.setColorAt(stop, QColor(color))
        p.fillRect(self.rect(), sky)
        rng = Random(202)
        p.setPen(Qt.NoPen)
        for i in range(75):
            p.setBrush(QColor(255, 250, 237, rng.randint(80, 230)))
            r = rng.uniform(.45, 1.45)
            p.drawEllipse(QPointF(rng.random()*w, rng.random()*h*.68), r, r)
        moon = QPainterPath()
        moon.addEllipse(QPointF(w*.88, h*.30), 17, 17)
        shade = QPainterPath()
        shade.addEllipse(QPointF(w*.88+7, h*.30-5), 16, 16)
        p.fillPath(moon.subtracted(shade), QColor("#fff4c8"))
        for color, heights in (
            ("#7365b4", [64,48,66,57,75,80,70,64,73,55,64]),
            ("#46458d", [50,68,80,75,86,89,77,83,69,75,54]),
            ("#272f67", [72,81,79,88,92,95,90,83,87,73,68]),
            ("#191f4a", [80,88,94,96,99,100,98,96,91,85,79]),
        ):
            points = [QPointF(i*w/10, y*h/100) for i,y in enumerate(heights)]
            p.setBrush(QColor(color))
            p.drawPolygon(QPolygonF(points + [QPointF(w,h), QPointF(0,h)]))
        p.end()


class LookButton(QPushButton):
    """Use the actual clock renderer for each selectable sample."""

    def __init__(self, name, appearance=None, manage=True):
        super().__init__(name)
        self.setAccessibleName(name + " preset")
        self.setAutoDefault(False)
        self.setCheckable(True)
        self.setMinimumSize(108, 104)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.more = None
        if appearance is not None and manage:
            self.setAccessibleName(name + " theme")
            self.setToolTip(name)
            self.more = QPushButton("•••", self)
            self.more.setAccessibleName("Manage " + name)
            self.more.setAutoDefault(False)
            self.more.setFixedSize(32, 24)
            self.more.setStyleSheet("QPushButton { padding:0; border:0; background:transparent; color:#4c409a; } QPushButton:hover, QPushButton:focus { background:#dcd6ff; }")
            self.more.move(4, self.height()-29)
        if appearance is not None and not manage:
            self.setToolTip(name)
        sample = ClockDisplay(appearance or styled(DEFAULT_APPEARANCE, name), self, display_scale=.65)
        sample.set_clock_time(datetime(2000, 1, 1, 22, 8))
        sample.hide()
        self.sample = sample

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.more:
            self.more.move(4, self.height()-29)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        active = self.isChecked()
        edge = "#6951d4" if active or self.hasFocus() else "#aaa0e2" if self.underMouse() else "#dcdfee"
        p.setPen(QPen(QColor(edge), 2 if active or self.hasFocus() else 1,
                      Qt.DashLine if self.hasFocus() else Qt.SolidLine))
        p.setBrush(QColor("#efecff" if active else "#ffffff"))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1), 12, 12)
        box = QRectF(7, 7, self.width()-14, self.height()-38)
        p.setPen(Qt.NoPen)
        backdrop = {"Arcade":"#000000", "Midnight":"#211e3c", "Parchment":"#fff6df",
                    "Pine":"#103931", "Afterglow":"#36253e", "Overlay":"#575b89"}
        p.setBrush(QColor(backdrop.get(self.text(), "#575b89")))
        p.drawRoundedRect(box, 7, 7)
        if not hasattr(self, "image"):
            self.image = QPixmap(self.sample.size())
            self.image.fill(Qt.transparent)
            self.sample.render(self.image, QPoint(), QRegion(), QFrame.DrawChildren)
        size = self.sample.size().scaled(box.adjusted(13, 5, -13, -5).size().toSize(), Qt.KeepAspectRatio)
        target = QRectF(0, 0, size.width(), size.height())
        target.moveCenter(box.center())
        p.drawPixmap(target, self.image, QRectF(self.image.rect()))
        p.setPen(QColor("#5137b8" if active else "#31344d"))
        font = self.font()
        font.setBold(active)
        p.setFont(font)
        left = 36 if self.more else 4
        right = 28 if active else 5
        width = self.width() - left - right
        label = p.fontMetrics().elidedText(self.text(), Qt.ElideRight, width)
        p.drawText(left, self.height()-31, width, 28, Qt.AlignCenter, label)
        if active:
            p.setBrush(QColor("#654bd1"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(self.width()-18, self.height()-17), 8, 8)
            p.setPen(QPen(Qt.white, 2))
            p.drawPolyline(QPolygonF([QPointF(self.width()-22,self.height()-17),
                                      QPointF(self.width()-19,self.height()-14),
                                      QPointF(self.width()-14,self.height()-20)]))
        p.end()


class Switch(QCheckBox):
    """Keep native checkbox keyboard and accessibility behavior."""

    def sizeHint(self):
        return QSize(54 + self.fontMetrics().horizontalAdvance(self.text()),
                     max(30, self.fontMetrics().height()+10))

    def hitButton(self, point):
        return self.rect().contains(point)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        y = self.height() / 2
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#654eca" if self.isChecked() else "#939ab2"))
        p.drawRoundedRect(QRectF(4, y-10, 36, 20), 10, 10)
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(30 if self.isChecked() else 14, y), 7, 7)
        p.setPen(QColor("#292b47"))
        p.drawText(self.rect().adjusted(49, 0, 0, 0), Qt.AlignLeft | Qt.AlignVCenter, self.text())
        if self.hasFocus():
            p.setPen(QPen(QColor("#6756cc"), 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 6, 6)
        p.end()
