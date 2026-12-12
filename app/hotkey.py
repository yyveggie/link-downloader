"""全局快捷键：软件在后台或最小化到托盘 / 菜单栏时也能响应。

Windows：RegisterHotKey。macOS：Carbon 的 RegisterEventHotKey（系统里唯一不需要「辅助功能」权限的全局快捷键接口，
按下时系统把事件交给本程序的事件循环，Qt 的事件循环里照样能收到）。

快捷键写法：「Ctrl+Alt+D」这样用 + 连起来，最后是字母、数字或 F1~F12。
Mac 上按键盘上印的名字理解：Ctrl = ⌃ Control，Alt / Option = ⌥，Cmd / Command = ⌘，Shift = ⇧；
默认的 Ctrl+Alt+D 在 Mac 上就是 ⌃⌥D（和系统自带的快捷键不冲突）。
"""
import ctypes
import sys
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

IS_MAC = sys.platform == 'darwin'

WM_HOTKEY = 0x0312
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
_MODS = {'ctrl': MOD_CONTROL, 'control': MOD_CONTROL, 'alt': MOD_ALT, 'shift': MOD_SHIFT, 'win': MOD_WIN}
HOTKEY_ID = 0xB17E

# macOS（Carbon）的修饰键和虚拟键码
_MAC_CMD, _MAC_SHIFT, _MAC_OPTION, _MAC_CONTROL = 1 << 8, 1 << 9, 1 << 11, 1 << 12
_MAC_MODS = {'ctrl': _MAC_CONTROL, 'control': _MAC_CONTROL, 'alt': _MAC_OPTION, 'option': _MAC_OPTION,
             'opt': _MAC_OPTION, 'shift': _MAC_SHIFT, 'cmd': _MAC_CMD, 'command': _MAC_CMD, 'meta': _MAC_CMD,
             'win': _MAC_CMD}
_MAC_KEYS = {
    'A': 0x00, 'S': 0x01, 'D': 0x02, 'F': 0x03, 'H': 0x04, 'G': 0x05, 'Z': 0x06, 'X': 0x07, 'C': 0x08, 'V': 0x09,
    'B': 0x0B, 'Q': 0x0C, 'W': 0x0D, 'E': 0x0E, 'R': 0x0F, 'Y': 0x10, 'T': 0x11, '1': 0x12, '2': 0x13, '3': 0x14,
    '4': 0x15, '6': 0x16, '5': 0x17, '9': 0x19, '7': 0x1A, '8': 0x1C, '0': 0x1D, 'O': 0x1F, 'U': 0x20, 'I': 0x22,
    'P': 0x23, 'L': 0x25, 'J': 0x26, 'K': 0x28, 'N': 0x2D, 'M': 0x2E,
    'F1': 0x7A, 'F2': 0x78, 'F3': 0x63, 'F4': 0x76, 'F5': 0x60, 'F6': 0x61, 'F7': 0x62, 'F8': 0x64, 'F9': 0x65,
    'F10': 0x6D, 'F11': 0x67, 'F12': 0x6F,
}
_MAC_SYMBOLS = ((_MAC_CONTROL, '⌃'), (_MAC_OPTION, '⌥'), (_MAC_SHIFT, '⇧'), (_MAC_CMD, '⌘'))

FORMAT_HINT = ('需要 Ctrl / Option / Cmd + 字母、数字或 F1~F12，例如 Ctrl+Alt+D（⌃⌥D）' if IS_MAC else
               '需要 Ctrl / Alt / Win + 字母、数字或 F1~F12，例如 Ctrl+Alt+D')


def _split(seq):
    parts = [p.strip().lower() for p in (seq or '').replace(' ', '').split('+') if p.strip()]
    if len(parts) < 2:
        return None
    key = parts[-1].upper()
    if not ((len(key) == 1 and (key.isalpha() or key.isdigit()))
            or (key.startswith('F') and key[1:].isdigit() and 1 <= int(key[1:]) <= 12)):
        return None
    return parts[:-1], key


def parse(seq):
    """'Ctrl+Alt+D' → (修饰键, 键码)；格式不对返回 None。Windows 是虚拟键码，Mac 是 Carbon 的键码。"""
    sp = _split(seq)
    if not sp:
        return None
    names, key = sp
    table = _MAC_MODS if IS_MAC else _MODS
    mods = 0
    for p in names:
        if p not in table:
            return None
        mods |= table[p]
    if IS_MAC:
        if not mods & (_MAC_CONTROL | _MAC_OPTION | _MAC_CMD):
            return None      # 至少要有 Control / Option / Command，避免和普通打字冲突
        return mods, _MAC_KEYS[key]
    vk = ord(key) if len(key) == 1 else 0x70 + int(key[1:]) - 1
    if not mods & (MOD_CONTROL | MOD_ALT | MOD_WIN):
        return None          # 至少要有 Ctrl / Alt / Win，避免和普通打字冲突
    return mods, vk


def display(seq):
    """界面上显示的写法：Mac 上用 ⌃⌥⇧⌘ 符号（「Ctrl+Alt+D」→「⌃⌥D」），其他平台原样。"""
    if not IS_MAC or not seq:
        return seq
    parsed, sp = parse(seq), _split(seq)
    if not parsed or not sp:
        return seq
    return ''.join(sym for bit, sym in _MAC_SYMBOLS if parsed[0] & bit) + sp[1]


class _Filter(QAbstractNativeEventFilter):
    def __init__(self, emitter):
        super().__init__()
        self.emitter = emitter

    def nativeEventFilter(self, event_type, message):
        if event_type in (b'windows_generic_MSG', b'windows_dispatcher_MSG'):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                self.emitter.activated.emit()
                return True, 0
        return False, 0


# ---------------------------------------------------------------- macOS：Carbon RegisterEventHotKey
class _EventTypeSpec(ctypes.Structure):
    _fields_ = [('eventClass', ctypes.c_uint32), ('eventKind', ctypes.c_uint32)]


class _EventHotKeyID(ctypes.Structure):
    _fields_ = [('signature', ctypes.c_uint32), ('id', ctypes.c_uint32)]


def _fourcc(s):
    return int.from_bytes(s.encode('ascii'), 'big')


_HANDLER_PROC = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)


class _MacHotkey:
    """一个 Carbon 全局快捷键。按下时在主线程里调用 callback。"""

    def __init__(self, callback):
        self._callback = callback
        self._ref = None
        self._handler = None
        c = ctypes.CDLL('/System/Library/Frameworks/Carbon.framework/Carbon')
        c.GetApplicationEventTarget.restype = ctypes.c_void_p
        c.GetApplicationEventTarget.argtypes = []
        c.InstallEventHandler.restype = ctypes.c_int32
        c.InstallEventHandler.argtypes = [ctypes.c_void_p, _HANDLER_PROC, ctypes.c_ulong,
                                          ctypes.POINTER(_EventTypeSpec), ctypes.c_void_p,
                                          ctypes.POINTER(ctypes.c_void_p)]
        c.RegisterEventHotKey.restype = ctypes.c_int32
        c.RegisterEventHotKey.argtypes = [ctypes.c_uint32, ctypes.c_uint32, _EventHotKeyID, ctypes.c_void_p,
                                          ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
        c.UnregisterEventHotKey.restype = ctypes.c_int32
        c.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]
        self._c = c
        self._proc = _HANDLER_PROC(self._on_event)      # 留着引用：被回收后系统再回调会崩溃
        spec = _EventTypeSpec(_fourcc('keyb'), 5)       # kEventClassKeyboard / kEventHotKeyPressed
        handler = ctypes.c_void_p()
        err = c.InstallEventHandler(c.GetApplicationEventTarget(), self._proc, 1, ctypes.byref(spec), None,
                                    ctypes.byref(handler))
        if err:
            raise OSError(f'InstallEventHandler 失败（{err}）')
        self._handler = handler

    def _on_event(self, _call_ref, _event, _user):
        try:
            self._callback()
        except Exception:  # noqa: BLE001 - 异常不能抛回系统
            pass
        return 0

    def register(self, mods, keycode):
        self.unregister()
        ref = ctypes.c_void_p()
        err = self._c.RegisterEventHotKey(keycode, mods, _EventHotKeyID(_fourcc('VDhk'), 1),
                                          self._c.GetApplicationEventTarget(), 0, ctypes.byref(ref))
        if err:
            return False        # -9878 eventHotKeyExistsErr：被别的程序占用了
        self._ref = ref
        return True

    def unregister(self):
        if self._ref:
            self._c.UnregisterEventHotKey(self._ref)
            self._ref = None


class GlobalHotkey(QObject):
    activated = Signal()

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.current = ''
        self._filter = None
        self._mac = None
        if sys.platform == 'win32':
            self._filter = _Filter(self)
            app.installNativeEventFilter(self._filter)
        elif IS_MAC:
            try:
                self._mac = _MacHotkey(self.activated.emit)
            except (OSError, AttributeError):
                self._mac = None        # 系统没有 Carbon 了：设置里注册时会提示失败

    def register(self, seq):
        """注册（会先取消旧的）。返回 True / False（快捷键格式不对或已被其它程序占用）。"""
        self.unregister()
        if not seq or not (sys.platform == 'win32' or self._mac):
            return False
        parsed = parse(seq)
        if not parsed:
            return False
        mods, vk = parsed
        if self._mac:
            if self._mac.register(mods, vk):
                self.current = seq
                return True
            return False
        if ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, mods | MOD_NOREPEAT, vk):
            self.current = seq
            return True
        return False

    def unregister(self):
        if self._mac:
            self._mac.unregister()
        elif sys.platform == 'win32' and self.current:
            ctypes.windll.user32.UnregisterHotKey(None, HOTKEY_ID)
        self.current = ''
