import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path


@dataclass
class Settings:
    delay_hours: int = 72
    interval_minutes: int = 60
    start_with_windows: bool = True
    merge_old_folders: bool = False
    auto_arrange_icons: bool = True
    watch_downloads: bool = True
    quick_folder: bool = True


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA")
    d = Path(base) / "DesktopOrganizer" if base else Path.home() / ".desktop_organizer"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_settings(path: Path) -> Settings:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        known = {f.name for f in fields(Settings)}
        s = Settings(**{k: v for k, v in raw.items() if k in known})
    except (OSError, ValueError, TypeError):
        return Settings()
    s.delay_hours = max(1, min(720, int(s.delay_hours)))
    s.interval_minutes = max(1, int(s.interval_minutes))
    return s


def save_settings(s: Settings, path: Path) -> None:
    Path(path).write_text(json.dumps(asdict(s), ensure_ascii=False, indent=2), encoding="utf-8")
