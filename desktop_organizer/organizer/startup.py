import sys

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "DesktopOrganizer"


class _WinReg:
    def set_value(self, key, name, value):
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)

    def delete_value(self, key, name):
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except FileNotFoundError:
            pass


def set_start_with_windows(enabled: bool, exe_path: str, registry=None) -> None:
    reg = registry or _WinReg()
    if enabled:
        reg.set_value(RUN_KEY, VALUE_NAME, f'"{exe_path}"')
    else:
        reg.delete_value(RUN_KEY, VALUE_NAME)


def current_exe() -> str:
    return sys.executable if getattr(sys, "frozen", False) else sys.argv[0]
