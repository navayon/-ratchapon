import re
import time
from dataclasses import dataclass
from pathlib import Path

_SUFFIX = re.compile(r"(\s*\(\d+\)|\s*-\s*copy|\s*-\s*สำเนา|_copy)$", re.IGNORECASE)


@dataclass(frozen=True)
class FileInfo:
    path: Path
    mtime: float


def group_key(path: Path) -> str:
    stem = path.stem.strip()
    while True:
        new = _SUFFIX.sub("", stem).strip()
        if new == stem:
            break
        stem = new
    return stem.lower() + path.suffix.lower()


def split_versions(files: list[FileInfo]) -> tuple[FileInfo, list[FileInfo]]:
    ordered = sorted(files, key=lambda f: -f.mtime)  # stable: ties keep input order
    return ordered[0], ordered[1:]


def old_name(path: Path, mtime: float) -> str:
    day = time.strftime("%Y-%m-%d", time.localtime(mtime))
    return f"{path.stem}_เก่า_{day}{path.suffix}"
