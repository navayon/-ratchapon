import sys
from pathlib import Path


def _known_folder(guid_parts, fallback: str) -> Path:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        a, b, c, tail = guid_parts
        fid = GUID(a, b, c, (ctypes.c_ubyte * 8)(*tail))
        buf = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(buf)) == 0:
            path = Path(buf.value)
            ctypes.windll.ole32.CoTaskMemFree(buf)
            return path
    return Path.home() / fallback


def desktop_dir() -> Path:
    # FOLDERID_Desktop {B4BFCC3A-DB2C-424C-B029-7FE99A87C641}
    return _known_folder((0xB4BFCC3A, 0xDB2C, 0x424C, (0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41)), "Desktop")


def downloads_dir() -> Path:
    # FOLDERID_Downloads {374DE290-123F-4565-9164-39C4925E467B}
    return _known_folder((0x374DE290, 0x123F, 0x4565, (0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B)), "Downloads")
