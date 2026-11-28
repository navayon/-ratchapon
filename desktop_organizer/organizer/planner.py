import os
import stat
import time
from dataclasses import dataclass
from pathlib import Path

from .folders import group_for_folder
from .categories import SKIP_EXTENSIONS, VERSIONED, category_for
from .settings import Settings
from .versions import FileInfo, group_key, old_name, split_versions

ORGANIZED = "Organized"
OLD = "เก่า"
OLD_FOLDERS = "โฟลเดอร์เดิม"
QUICK = "ด่วน"


@dataclass(frozen=True)
class Move:
    src: Path
    dest: Path


def _is_hidden(p: Path, st: os.stat_result) -> bool:
    if p.name.startswith((".", "~$")):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM)) if attrs else False


def _eligible(desktop: Path, now: float, settings: Settings) -> list[FileInfo]:
    out = []
    for p in sorted(desktop.iterdir()):
        try:
            st = p.stat()
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode) or p.is_symlink():
            continue
        if _is_hidden(p, st) or p.suffix.lower() in SKIP_EXTENSIONS:
            continue
        if st.st_mtime > now or now - st.st_mtime < settings.delay_hours * 3600:
            continue
        out.append(FileInfo(p, st.st_mtime))
    return out


def _old_folders(desktop: Path, now: float, settings: Settings) -> list[Move]:
    out = []
    for p in sorted(desktop.iterdir()):
        try:
            st = p.stat()
        except OSError:
            continue
        if not stat.S_ISDIR(st.st_mode) or p.is_symlink() or p.name in (ORGANIZED, QUICK):
            continue
        if _is_hidden(p, st) or st.st_mtime > now or now - st.st_mtime < settings.delay_hours * 3600:
            continue
        out.append(Move(p, desktop / ORGANIZED / OLD_FOLDERS / group_for_folder(p, settings.folder_groups) / p.name))
    return out


def build_plan(desktop: Path, now: float, settings: Settings) -> list[Move]:
    desktop = Path(desktop)
    root = desktop / ORGANIZED
    demotions: list[Move] = []
    moves: list[Move] = []
    groups: dict[tuple, list[FileInfo]] = {}

    for f in _eligible(desktop, now, settings):
        cat = category_for(f.path)
        if cat[0] in VERSIONED:
            groups.setdefault((cat, group_key(f.path)), []).append(f)
        else:
            moves.append(Move(f.path, root.joinpath(*cat) / f.path.name))

    for (cat, key), desk_files in groups.items():
        dest_dir = root.joinpath(*cat)
        peers = []
        if dest_dir.is_dir():
            for p in sorted(dest_dir.iterdir()):
                if p.is_file() and group_key(p) == key:
                    peers.append(FileInfo(p, p.stat().st_mtime))
        peer_paths = {f.path for f in peers}
        newest, olds = split_versions(peers + desk_files)  # peers first: win ties
        for f in olds:
            target = dest_dir / OLD / old_name(f.path, f.mtime)
            (demotions if f.path in peer_paths else moves).append(Move(f.path, target))
        if newest.path not in peer_paths:
            moves.append(Move(newest.path, dest_dir / newest.path.name))

    if settings.merge_old_folders:
        moves += _old_folders(desktop, now, settings)
    return demotions + moves


def build_dated_plan(folder: Path, now: float, settings: Settings) -> list[Move]:
    """Sort top-level files into <folder>/YYYY/MM/DD/ by the file's own date."""
    folder = Path(folder)
    out = []
    for f in _eligible(folder, now, replace_delay(settings, 1)):
        t = time.localtime(f.mtime)
        out.append(Move(f.path, folder / f"{t.tm_year:04d}" / f"{t.tm_mon:02d}" / f"{t.tm_mday:02d}" / f.path.name))
    return out


def replace_delay(settings: Settings, hours: int) -> Settings:
    from dataclasses import replace

    return replace(settings, delay_hours=hours)
