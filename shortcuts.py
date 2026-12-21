"""Opt-in global shortcuts. Reserve only Ctrl+Alt+Shift+C and Ctrl+Alt+Shift+L."""

import ctypes as c

from PySide6.QtCore import QAbstractNativeEventFilter, QSocketNotifier


class WindowsKeys(QAbstractNativeEventFilter):
    def __init__(self, app, actions):
        super().__init__()
        from ctypes.wintypes import MSG
        self.message = MSG
        self.app = app
        self.actions = {}
        for index, action in enumerate(actions):
            key_id = 0x5310 + index
            # MOD_NOREPEAT | MOD_CONTROL | MOD_ALT | MOD_SHIFT
            if not c.windll.user32.RegisterHotKey(None, key_id, 0x4007, (0x43, 0x4c)[index]):
                self.close()
                raise OSError("Shortcut unavailable")
            self.actions[key_id] = action
        app.installNativeEventFilter(self)

    def nativeEventFilter(self, kind, message):
        msg = self.message.from_address(int(message))
        if msg.message == 0x312 and msg.wParam in self.actions:
            self.actions[msg.wParam]()
            return True, 0
        return False, 0

    def close(self):
        self.app.removeNativeEventFilter(self)
        for key_id in self.actions:
            c.windll.user32.UnregisterHotKey(None, key_id)
        self.actions.clear()


class Screens(c.Structure):
    _fields_ = [('data', c.POINTER(c.c_uint32)), ('remaining', c.c_int), ('offset', c.c_int)]


class XKeys:
    """A dedicated XCB connection releases all passive grabs on disconnect."""

    def __init__(self, actions):
        x = self.x = c.CDLL("libxcb.so.1")
        symbols = c.CDLL("libxcb-keysyms.so.1")
        self.free = c.CDLL(None).free
        ptr = c.c_void_p
        x.xcb_connect.restype = ptr
        x.xcb_get_setup.restype = ptr
        x.xcb_setup_roots_iterator.restype = Screens
        x.xcb_request_check.restype = ptr
        x.xcb_poll_for_event.restype = ptr
        symbols.xcb_key_symbols_alloc.restype = ptr
        symbols.xcb_key_symbols_get_keycode.restype = c.POINTER(c.c_ubyte)
        screen = c.c_int()
        conn = self.conn = ptr(x.xcb_connect(None, c.byref(screen)))
        self.notifier = None
        self.actions = {}
        self.down = set()
        self.released = {}
        try:
            if not conn or x.xcb_connection_has_error(conn):
                raise OSError("No X connection")
            roots = x.xcb_setup_roots_iterator(ptr(x.xcb_get_setup(conn)))
            for _ in range(screen.value):
                x.xcb_screen_next(c.byref(roots))
            root = roots.data[0]
            table = ptr(symbols.xcb_key_symbols_alloc(conn))
            if not table:
                raise OSError("No keyboard mapping")
            try:
                for index, action in enumerate(actions):
                    codes = symbols.xcb_key_symbols_get_keycode(table, (0x63, 0x6c)[index])
                    if not codes:
                        raise OSError("Missing key")
                    key = codes[0]
                    self.free(codes)
                    if not key:
                        raise OSError("Missing key")
                    self.actions[key] = action
                    for locks in (0, 2, 16, 18):  # Caps Lock and Num Lock
                        cookie = x.xcb_grab_key_checked(conn, 0, root, 13 | locks, key, 1, 1)
                        error = x.xcb_request_check(conn, cookie)
                        if error:
                            self.free(ptr(error))
                            raise OSError("Shortcut unavailable")
            finally:
                symbols.xcb_key_symbols_free(table)
            self.notifier = QSocketNotifier(x.xcb_get_file_descriptor(conn), QSocketNotifier.Read)
            self.notifier.activated.connect(self.dispatch)
        except Exception:
            self.close()
            raise

    def dispatch(self):
        while self.conn and (event := self.x.xcb_poll_for_event(self.conn)):
            kind, code = c.string_at(event, 2)
            # Core X11 autorepeat sends a release/press pair with one timestamp.
            timestamp = c.c_uint32.from_address(event + 4).value
            self.free(c.c_void_p(event))
            if kind == 3:
                self.down.discard(code)
                self.released[code] = timestamp
            elif kind == 2 and code in self.actions and code not in self.down:
                self.down.add(code)
                if self.released.get(code) != timestamp:
                    self.actions[code]()

    def close(self):
        if self.notifier:
            self.notifier.setEnabled(False)
            self.notifier.deleteLater()
            self.notifier = None
        if self.conn:
            self.x.xcb_disconnect(self.conn)
            self.conn = None


def register(app, actions):
    if app.platformName() == "windows":
        return WindowsKeys(app, actions)
    if app.platformName() == "xcb":
        return XKeys(actions)
    raise OSError("Global shortcuts unavailable")
