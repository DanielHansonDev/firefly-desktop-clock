"""Keep the clock accessible as the desktop changes."""

from PySide6.QtCore import QObject, QPoint, QTimer, Signal
from PySide6.QtGui import QRegion


def recovered_position(window, screen_areas):
    """Return the closest usable position in Qt logical coordinates."""
    visible = QRegion()
    for area in screen_areas:
        visible |= QRegion(area)
    if not screen_areas or QRegion(window).subtracted(visible).isEmpty():
        return window.topLeft()

    origin = window.topLeft()

    def clamp(area):
        max_x = max(area.left(), area.right() - window.width() + 1)
        max_y = max(area.top(), area.bottom() - window.height() + 1)
        return QPoint(
            min(max(origin.x(), area.left()), max_x),
            min(max(origin.y(), area.top()), max_y),
        )

    return min(
        (clamp(area) for area in screen_areas),
        key=lambda point: (point.x() - origin.x()) ** 2 + (point.y() - origin.y()) ** 2,
    )


def snapped_position(window, area, margin=14):
    point = window.topLeft()
    for value, low, high, setter in (
        (point.x(), area.left(), area.right()-window.width()+1, point.setX),
        (point.y(), area.top(), area.bottom()-window.height()+1, point.setY),
    ):
        nearest = min((low, high), key=lambda edge: abs(edge-value))
        if abs(nearest-value) <= margin:
            setter(nearest)
    return point


class WindowManager(QObject):
    position_recovered = Signal()

    def __init__(self, app, clock):
        super().__init__(clock)
        self.app = app
        self.clock = clock
        self.schedule_anchor = None
        self.recovery_timer = QTimer(self)
        self.recovery_timer.setSingleShot(True)
        self.recovery_timer.timeout.connect(self.recover_position)
        for screen in app.screens():
            self.watch_screen(screen)
        app.screenAdded.connect(self.watch_screen)
        app.screenRemoved.connect(self.queue_recovery)
        app.primaryScreenChanged.connect(self.queue_recovery)

    def watch_screen(self, screen):
        screen.geometryChanged.connect(self.queue_recovery)
        screen.availableGeometryChanged.connect(self.queue_recovery)
        self.queue_recovery()

    def queue_recovery(self):
        # Work areas may change in several steps during a monitor reconfiguration.
        self.recovery_timer.start(150)

    def recover_position(self, notify=True):
        areas = [screen.availableGeometry() for screen in self.app.screens()]
        geometry = self.clock.geometry()
        position = recovered_position(geometry, areas)
        if position != geometry.topLeft():
            self.clock.move(position)
            if notify and self.schedule_anchor is None:
                self.position_recovered.emit()

    def apply_appearance(self, appearance, scheduled, save_position=False):
        if appearance == self.clock.appearance and (scheduled or self.schedule_anchor is None):
            return
        anchor = self.schedule_anchor
        if anchor is None:
            anchor = self.clock.pos()

        self.clock.apply_appearance(appearance)
        if self.clock.pos() != anchor:
            self.clock.move(anchor)
        self.schedule_anchor = None
        self.recover_position(notify=save_position and not scheduled)
        if scheduled and self.clock.pos() != anchor:
            self.schedule_anchor = anchor

    def finish_drag(self, snap=False):
        if snap:
            rect = self.clock.geometry()
            screen = self.app.screenAt(rect.center())
            if screen:
                self.clock.move(snapped_position(rect, screen.availableGeometry()))
        self.schedule_anchor = None
        self.recover_position(notify=False)

    def reset_position(self):
        self.schedule_anchor = None
        self.move_to(self.app.primaryScreen())

    def move_to(self, screen):
        self.schedule_anchor = None
        if screen is None:
            return
        available = screen.availableGeometry()
        self.clock.move(
            max(available.left(), available.right() - self.clock.width() - 15),
            max(available.top(), min(available.top()+16, available.bottom()-self.clock.height()+1))
        )
        self.recover_position()
