from organizer.startup import RUN_KEY, VALUE_NAME, set_start_with_windows


class FakeReg:
    def __init__(self):
        self.values = {}

    def set_value(self, key, name, value):
        self.values[(key, name)] = value

    def delete_value(self, key, name):
        self.values.pop((key, name), None)


def test_enable_writes_run_key():
    reg = FakeReg()
    set_start_with_windows(True, r"C:\App\DesktopOrganizer.exe", reg)
    assert reg.values[(RUN_KEY, VALUE_NAME)] == '"C:\\App\\DesktopOrganizer.exe"'


def test_disable_removes_key():
    reg = FakeReg()
    set_start_with_windows(True, "x.exe", reg)
    set_start_with_windows(False, "x.exe", reg)
    assert (RUN_KEY, VALUE_NAME) not in reg.values


def test_disable_when_absent_is_ok():
    set_start_with_windows(False, "x.exe", FakeReg())
