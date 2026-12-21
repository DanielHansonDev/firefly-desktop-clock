"""Color swatches and sliders used by clock settings."""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QColorDialog, QButtonGroup, QHBoxLayout, QLabel, QPushButton, QSlider, QStyle,
    QStyleOptionSlider, QToolButton, QWidget,
)


class SwatchButton(QToolButton):
    def __init__(self, name, color):
        super().__init__()
        self.color = QColor(color)
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.setCheckable(True)
        self.setFixedSize(32, 32)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.hasFocus():
            painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Text), 1,
                                Qt.PenStyle.DashLine))
            painter.drawEllipse(QRectF(1, 1, 30, 30))
        edge = QPalette.ColorRole.Highlight if self.isChecked() else QPalette.ColorRole.Mid
        painter.setPen(QPen(self.palette().color(edge), 2 if self.isChecked() else 1))
        painter.setBrush(self.color)
        painter.drawEllipse(QRectF(4, 4, 24, 24))
        if self.isChecked():
            mark = Qt.GlobalColor.black if self.color.lightnessF() > 0.5 else Qt.GlobalColor.white
            painter.setPen(QPen(mark, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(10, 16), QPointF(14, 20))
            painter.drawLine(QPointF(14, 20), QPointF(22, 12))


class SwatchPicker(QWidget):
    valueChanged = Signal(object)

    def __init__(self, colors, label, allow_inherit=False):
        super().__init__()
        self.setAccessibleName(label)
        self.group = QButtonGroup(self)
        self.buttons = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        if allow_inherit:
            inherit = QPushButton("Inherit")
            inherit.setCheckable(True)
            inherit.setAutoDefault(False)
            self.add_choice(layout, None, inherit)
        for name, color in colors.items():
            self.add_choice(layout, name, SwatchButton(name, color))
        self.custom = QPushButton("Hex…")
        self.custom.setAutoDefault(False)
        self.custom.setCheckable(True)
        self.custom.setAccessibleName(label + " custom color")
        self.group.addButton(self.custom)
        layout.addWidget(self.custom)
        self.custom.clicked.connect(self.pick_color)
        layout.addStretch()
        self.set_value(next(iter(self.buttons)))

    def add_choice(self, layout, value, button):
        self.group.addButton(button)
        self.buttons[value] = button
        layout.addWidget(button)
        button.clicked.connect(lambda: self.choose(value))

    def choose(self, value):
        self.set_value(value)
        self.valueChanged.emit(value)

    def set_value(self, value):
        self.selected = value
        button = self.buttons.get(value, self.custom)
        self.custom.setText(value if button == self.custom else "Hex…")
        button.setChecked(True)
        self.setFocusProxy(button)

    def value(self):
        return self.selected

    def pick_color(self):
        initial = getattr(self.buttons.get(self.selected), "color", None)
        color = QColorDialog.getColor(initial or QColor(self.selected or "#ffffff"), self,
                                     self.accessibleName(), QColorDialog.DontUseNativeDialog)
        if color.isValid():
            self.choose(color.name())
        else:
            self.set_value(self.selected)


class JumpSlider(QSlider):
    """A native slider that can be grabbed or clicked anywhere on the track."""

    def __init__(self, label, minimum, maximum, page_step):
        super().__init__(Qt.Orientation.Horizontal)
        self.setAccessibleName(label)
        self.setRange(minimum, maximum)
        self.setPageStep(page_step)
        self.grab_offset = 0

    def track_geometry(self):
        options = QStyleOptionSlider()
        self.initStyleOption(options)
        control = QStyle.ComplexControl.CC_Slider
        groove = self.style().subControlRect(control, options, QStyle.SubControl.SC_SliderGroove, self)
        handle = self.style().subControlRect(control, options, QStyle.SubControl.SC_SliderHandle, self)
        return options, groove, handle

    def pointer_value(self, x):
        options, groove, handle = self.track_geometry()
        position = round(x - self.grab_offset - groove.left())
        span = max(1, groove.width() - handle.width())
        return QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(), position, span, options.upsideDown,
        )

    def update_from_pointer(self, x, modifiers=Qt.NoModifier):
        self.setSliderPosition(self.pointer_value(x))

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        _, _, handle = self.track_geometry()
        x = event.position().x()
        self.grab_offset = (x - handle.left() if handle.contains(event.position().toPoint())
                            else handle.width() / 2)
        self.setSliderDown(True)
        self.update_from_pointer(x, event.modifiers())
        event.accept()

    def mouseMoveEvent(self, event):
        if self.isSliderDown() and event.buttons() & Qt.MouseButton.LeftButton:
            self.update_from_pointer(event.position().x(), event.modifiers())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.isSliderDown():
            self.update_from_pointer(event.position().x(), event.modifiers())
            self.setSliderDown(False)
            self.setValue(self.sliderPosition())
            event.accept()
        else:
            super().mouseReleaseEvent(event)


class PixelSlider(QWidget):
    valueChanged = Signal(int)
    previewChanged = Signal(int)

    def __init__(self, label, limits, page_step):
        super().__init__()
        self.slider = JumpSlider(label, *limits, page_step)
        self.slider.setTracking(False)
        self.setFocusProxy(self.slider)
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.readout.setMinimumWidth(self.readout.fontMetrics().horizontalAdvance(f"{limits[1]} px"))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.slider, stretch=1)
        layout.addWidget(self.readout)
        self.slider.valueChanged.connect(self.commit)
        self.slider.sliderMoved.connect(self.preview)
        self.readout.setText(f"{self.slider.value()} px")

    def preview(self, value):
        self.readout.setText(f"{value} px")
        self.previewChanged.emit(value)

    def commit(self, value):
        self.readout.setText(f"{value} px")
        self.valueChanged.emit(value)

    def set_value(self, value):
        self.slider.setValue(value)

    def value(self):
        return self.slider.value()
