"""Shared layout and typography for clock settings."""

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout
from PySide6.QtCore import Qt


def panel():
    frame = QFrame()
    frame.setObjectName("settingsPanel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(9)
    return frame, layout


def heading(text, large=False):
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    if large and font.pointSizeF() > 0:
        font.setPointSizeF(font.pointSizeF() + 4)
    label.setFont(font)
    return label


def description(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label
