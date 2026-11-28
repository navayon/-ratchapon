import queue
import socket
import sys
import time
from pathlib import Path
from dataclasses import replace

from .desktop import desktop_dir, downloads_dir
from .icons import arrange_desktop_icons
from .mover import MoveResult, apply_moves, undo_last
from .planner import QUICK, build_dated_plan, build_plan
from .settings import app_data_dir, load_settings, save_settings
from .startup import current_exe, set_start_with_windows
from .watcher import Watcher

_LOCK_PORT = 47653


def _single_instance() -> socket.socket | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", _LOCK_PORT))
    except OSError:
        return None
    return s


def _make_icon_image():
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 16, 58, 54), 6, fill=(255, 200, 60, 255))
    d.rounded_rectangle((6, 10, 28, 22), 4, fill=(240, 170, 30, 255))
    return img


def main() -> None:
    lock = _single_instance()
    if lock is None:
        return
    import tkinter as tk

    import pystray

    from .ui import PreviewWindow, SettingsWindow

    data = app_data_dir()
    settings_path, history_path = data / "settings.json", data / "history.json"
    state = {"settings": load_settings(settings_path)}
    desktop = desktop_dir()
    downloads = downloads_dir()
    quick = desktop / QUICK
    ui_queue: queue.Queue = queue.Queue()

    root = tk.Tk()
    root.withdraw()

    def pump() -> None:
        while True:
            try:
                ui_queue.get_nowait()()
            except queue.Empty:
                break
        root.after(200, pump)

    def notify(text: str) -> None:
        try:
            icon.notify(text, "Desktop Organizer")
        except Exception:
            pass

    def tidy_icons() -> None:
        if state["settings"].auto_arrange_icons:
            arrange_desktop_icons()

    def on_result(res: MoveResult) -> None:
        if res.moved:
            time.sleep(1)  # let Explorer notice the removed icons
            tidy_icons()
        parts = []
        if res.moved:
            parts.append(f"ย้าย {len(res.moved)} ไฟล์ (เมนูไอคอน > ย้อนกลับ เพื่อยกเลิก)")
        if res.failed:
            parts.append(f"ย้ายไม่ได้ {len(res.failed)} ไฟล์ จะลองใหม่รอบหน้า")
        notify(" · ".join(parts))

    def ensure_quick() -> None:
        if state["settings"].quick_folder:
            try:
                quick.mkdir(exist_ok=True)
            except OSError:
                pass

    def line_dir():
        cfg = state["settings"].line_folder.strip()
        path = Path(cfg) if cfg else downloads / "LINE"
        return None if path in (desktop, downloads) else path

    line_enabled = lambda: state["settings"].watch_line and line_dir() is not None

    class _LineWatcher(Watcher):
        @property
        def desktop(self):  # resolved on every check so settings changes apply
            return line_dir() or Path("/nonexistent")

        @desktop.setter
        def desktop(self, _value):
            pass

    no_merge = lambda: replace(state["settings"], merge_old_folders=False)
    watchers = [
        Watcher(desktop, lambda: state["settings"], history_path, on_result),
        Watcher(downloads, no_merge, history_path, on_result, enabled=lambda: state["settings"].watch_downloads),
        Watcher(quick, no_merge, history_path, on_result, enabled=lambda: state["settings"].quick_folder),
        _LineWatcher(desktop, no_merge, history_path, on_result, enabled=line_enabled, planner=build_dated_plan),
    ]

    def preview() -> None:
        s = replace(state["settings"], delay_hours=0)
        now = time.time() + 1
        plan = build_plan(desktop, now, s)
        extra = replace(s, merge_old_folders=False)
        if state["settings"].watch_downloads and downloads.is_dir():
            plan += build_plan(downloads, now, extra)
        if state["settings"].quick_folder and quick.is_dir():
            plan += build_plan(quick, now, extra)
        ld = line_dir()
        if line_enabled() and ld and ld.is_dir():
            plan += build_dated_plan(ld, now, replace(extra, delay_hours=0))

        def confirm(chosen):
            if chosen:
                on_result(apply_moves(chosen, history_path))

        if not plan:
            notify("ไม่มีไฟล์ที่ต้องจัดระเบียบ")
            return
        PreviewWindow(root, desktop, plan, confirm)

    def undo() -> None:
        restored, skipped = undo_last(history_path)
        notify("ไม่มีรายการให้ย้อนกลับ" if not (restored or skipped) else f"ย้อนกลับ {restored} ไฟล์" + (f" (ข้าม {skipped})" if skipped else ""))

    def open_settings() -> None:
        def save(new):
            state["settings"] = new
            save_settings(new, settings_path)
            set_start_with_windows(new.start_with_windows, current_exe())
            ensure_quick()
            tidy_icons()

        SettingsWindow(root, state["settings"], save)

    def quit_app() -> None:
        for w in watchers:
            w.stop()
        icon.stop()
        root.quit()

    post = lambda fn: (lambda *_: ui_queue.put(fn))
    icon = pystray.Icon(
        "DesktopOrganizer",
        _make_icon_image(),
        "Desktop Organizer",
        pystray.Menu(
            pystray.MenuItem("ดูตัวอย่างและจัดระเบียบตอนนี้", post(preview), default=True),
            pystray.MenuItem("ย้อนกลับครั้งล่าสุด", post(undo)),
            pystray.MenuItem("จัดไอคอนให้เรียบร้อย", post(lambda: arrange_desktop_icons())),
            pystray.MenuItem("ตั้งค่า", post(open_settings)),
            pystray.MenuItem("ออก", post(quit_app)),
        ),
    )
    set_start_with_windows(state["settings"].start_with_windows, current_exe())
    icon.run_detached()
    ensure_quick()
    for w in watchers:
        w.start()
    root.after(200, pump)
    root.mainloop()
    lock.close()
    sys.exit(0)
