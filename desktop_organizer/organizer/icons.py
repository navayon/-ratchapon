"""Arrange desktop icons (Windows only): turns on 'Auto arrange icons' and 'Align to grid'.

Thin Win32 shim, not unit-testable off Windows.
"""
import sys

_GWL_STYLE = -16
_LVS_AUTOARRANGE = 0x0100
_LVM_ARRANGE = 0x1016
_LVM_SETEXTENDEDLISTVIEWSTYLE = 0x1036
_LVS_EX_SNAPTOGRID = 0x00080000


def _find_listview(user32) -> int:
    progman = user32.FindWindowW("Progman", None)
    defview = user32.FindWindowExW(progman, None, "SHELLDLL_DefView", None) if progman else 0
    if not defview:  # desktop hosted under a WorkerW window
        worker = None
        while True:
            worker = user32.FindWindowExW(None, worker, "WorkerW", None)
            if not worker:
                break
            defview = user32.FindWindowExW(worker, None, "SHELLDLL_DefView", None)
            if defview:
                break
    return user32.FindWindowExW(defview, None, "SysListView32", None) if defview else 0


def arrange_desktop_icons() -> bool:
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowExW.restype = wintypes.HWND
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t

    lv = _find_listview(user32)
    if not lv:
        return False
    user32.SetWindowLongW(lv, _GWL_STYLE, user32.GetWindowLongW(lv, _GWL_STYLE) | _LVS_AUTOARRANGE)
    user32.SendMessageW(lv, _LVM_SETEXTENDEDLISTVIEWSTYLE, _LVS_EX_SNAPTOGRID, _LVS_EX_SNAPTOGRID)
    user32.SendMessageW(lv, _LVM_ARRANGE, 0, 0)
    return True
