"""Thin Tkinter windows. Logic lives in planner/mover/settings."""
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Callable

from .planner import Move
from .settings import Settings


class PreviewWindow:
    def __init__(self, root: tk.Tk, desktop: Path, plan: list[Move], on_confirm: Callable[[list[Move]], None]):
        self.plan = plan
        self.on_confirm = on_confirm
        self.win = tk.Toplevel(root)
        self.win.title("ตัวอย่างการจัดระเบียบ")
        self.win.geometry("860x480")
        ttk.Label(self.win, text=f"จะย้าย {len(plan)} ไฟล์ (ดับเบิลคลิกแถวเพื่อเอาออก/ใส่กลับ)").pack(anchor="w", padx=10, pady=8)
        cols = ("file", "dest")
        self.tree = ttk.Treeview(self.win, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("file", text="ไฟล์")
        self.tree.heading("dest", text="ปลายทาง")
        self.tree.column("file", width=300)
        self.tree.column("dest", width=520)
        self.rows: dict[str, Move] = {}
        self.excluded: set[str] = set()
        for m in plan:
            try:
                shown = str(m.dest.parent.relative_to(desktop))
            except ValueError:
                shown = str(m.dest.parent)
            iid = self.tree.insert("", "end", values=(m.src.name, shown))
            self.rows[iid] = m
        self.tree.pack(fill="both", expand=True, padx=10)
        self.tree.bind("<Double-1>", self._toggle)
        bar = ttk.Frame(self.win)
        bar.pack(fill="x", padx=10, pady=10)
        ttk.Button(bar, text="จัดระเบียบ", command=self._confirm).pack(side="right")
        ttk.Button(bar, text="ยกเลิก", command=self.win.destroy).pack(side="right", padx=6)

    def _toggle(self, _event) -> None:
        iid = self.tree.focus()
        if not iid:
            return
        if iid in self.excluded:
            self.excluded.discard(iid)
            self.tree.item(iid, tags=())
        else:
            self.excluded.add(iid)
            self.tree.item(iid, tags=("skip",))
        self.tree.tag_configure("skip", foreground="#999999")

    def _confirm(self) -> None:
        chosen = [m for iid, m in self.rows.items() if iid not in self.excluded]
        self.win.destroy()
        self.on_confirm(chosen)


class SettingsWindow:
    def __init__(self, root: tk.Tk, settings: Settings, on_save: Callable[[Settings], None]):
        self.on_save = on_save
        self.settings = settings
        self.win = tk.Toplevel(root)
        self.win.title("ตั้งค่า Desktop Organizer")
        self.win.resizable(False, False)
        pad = {"padx": 12, "pady": 6}
        self.delay = tk.IntVar(value=settings.delay_hours)
        self.interval = tk.IntVar(value=settings.interval_minutes)
        self.autostart = tk.BooleanVar(value=settings.start_with_windows)
        self.merge = tk.BooleanVar(value=settings.merge_old_folders)
        self.arrange = tk.BooleanVar(value=settings.auto_arrange_icons)
        self.downloads = tk.BooleanVar(value=settings.watch_downloads)
        self.quick = tk.BooleanVar(value=settings.quick_folder)
        self.line = tk.BooleanVar(value=settings.watch_line)
        self.line_path = tk.StringVar(value=settings.line_folder)
        ttk.Label(self.win, text="ย้ายไฟล์ที่วางไว้นานเกิน (ชั่วโมง, 1–720):").grid(row=0, column=0, sticky="w", **pad)
        ttk.Spinbox(self.win, from_=1, to=720, textvariable=self.delay, width=7).grid(row=0, column=1, **pad)
        ttk.Label(self.win, text="ตรวจทุก (นาที):").grid(row=1, column=0, sticky="w", **pad)
        ttk.Spinbox(self.win, from_=1, to=1440, textvariable=self.interval, width=7).grid(row=1, column=1, **pad)
        ttk.Checkbutton(self.win, text="เปิดพร้อม Windows", variable=self.autostart).grid(row=2, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(self.win, text="รวมโฟลเดอร์เก่าของฉันเข้า Organized\\โฟลเดอร์เดิม", variable=self.merge).grid(row=3, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(self.win, text="จัดไอคอนบนเดสก์ท็อปให้เรียงชิดกันอัตโนมัติ", variable=self.arrange).grid(row=4, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(self.win, text="จัดโฟลเดอร์ Downloads ด้วย", variable=self.downloads).grid(row=5, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(self.win, text="มีโฟลเดอร์ 'ด่วน' บนเดสก์ท็อปไว้วางไฟล์", variable=self.quick).grid(row=6, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(self.win, text="จัดไฟล์จาก LINE เข้าโฟลเดอร์ ปี\\เดือน\\วัน", variable=self.line).grid(row=7, column=0, columnspan=2, sticky="w", **pad)
        row = ttk.Frame(self.win)
        row.grid(row=8, column=0, columnspan=2, sticky="we", **pad)
        ttk.Label(row, text="โฟลเดอร์ LINE (ว่าง = Downloads\\LINE):").pack(anchor="w")
        ttk.Entry(row, textvariable=self.line_path, width=48).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="เลือก...", command=self._browse).pack(side="left", padx=4)
        ttk.Button(self.win, text="บันทึก", command=self._save).grid(row=9, column=1, sticky="e", **pad)

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(parent=self.win)
        if chosen:
            self.line_path.set(chosen)

    def _save(self) -> None:
        try:
            new = replace(
                self.settings,
                delay_hours=int(self.delay.get()),
                interval_minutes=int(self.interval.get()),
                start_with_windows=bool(self.autostart.get()),
                merge_old_folders=bool(self.merge.get()),
                auto_arrange_icons=bool(self.arrange.get()),
                watch_downloads=bool(self.downloads.get()),
                quick_folder=bool(self.quick.get()),
                watch_line=bool(self.line.get()),
                line_folder=self.line_path.get().strip(),
            )
        except (tk.TclError, ValueError):
            return
        self.win.destroy()
        self.on_save(new)
