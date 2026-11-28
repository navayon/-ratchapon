import json
import shutil
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .planner import Move


@dataclass
class MoveResult:
    moved: list[Move] = field(default_factory=list)
    failed: list[tuple[Move, str]] = field(default_factory=list)


_LOCK = threading.RLock()


def unique_path(p: Path) -> Path:
    if not p.exists():
        return p
    n = 1
    while True:
        cand = p.with_name(f"{p.stem} ({n}){p.suffix}")
        if not cand.exists():
            return cand
        n += 1


def _read(history_path: Path) -> list:
    try:
        return json.loads(Path(history_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _write(history_path: Path, batches: list) -> None:
    Path(history_path).parent.mkdir(parents=True, exist_ok=True)
    Path(history_path).write_text(json.dumps(batches, ensure_ascii=False), encoding="utf-8")


def _move_safely(src: Path, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    final = unique_path(dest)
    shutil.move(str(src), str(final))
    return final


def apply_moves(moves: list[Move], history_path: Path) -> MoveResult:
    with _LOCK:
        return _apply_moves(moves, history_path)


def _apply_moves(moves: list[Move], history_path: Path) -> MoveResult:
    result = MoveResult()
    for m in moves:
        try:
            final = _move_safely(m.src, m.dest)
        except OSError as e:
            result.failed.append((m, str(e)))
        else:
            result.moved.append(Move(m.src, final))
    if result.moved:
        batches = _read(history_path)
        batches.append([{"src": str(m.src), "dest": str(m.dest)} for m in result.moved])
        _write(history_path, batches)
    return result


def undo_last(history_path: Path) -> tuple[int, int]:
    with _LOCK:
        return _undo_last(history_path)


def _undo_last(history_path: Path) -> tuple[int, int]:
    batches = _read(history_path)
    if not batches:
        return (0, 0)
    batch = batches.pop()
    restored = skipped = 0
    for item in reversed(batch):
        src, dest = Path(item["src"]), Path(item["dest"])
        if not dest.exists():
            skipped += 1
            continue
        try:
            _move_safely(dest, src)
            restored += 1
        except OSError:
            skipped += 1
    _write(history_path, batches)
    return (restored, skipped)
