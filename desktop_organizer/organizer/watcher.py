import threading
import time
from pathlib import Path
from typing import Callable

from .mover import MoveResult, apply_moves
from .planner import Move, build_plan
from .settings import Settings


Planner = Callable[[Path, float, Settings], list[Move]]


def run_once(desktop: Path, settings: Settings, history_path: Path, now: float, planner: Planner = build_plan) -> MoveResult:
    return apply_moves(planner(desktop, now, settings), history_path)


class Watcher:
    def __init__(
        self,
        desktop: Path,
        get_settings: Callable[[], Settings],
        history_path: Path,
        on_result: Callable[[MoveResult], None],
        clock: Callable[[], float] = time.time,
        interval_seconds: float | None = None,
        enabled: Callable[[], bool] = lambda: True,
        planner: Planner = build_plan,
    ):
        self.desktop = Path(desktop)
        self.get_settings = get_settings
        self.history_path = Path(history_path)
        self.on_result = on_result
        self.clock = clock
        self.interval_seconds = interval_seconds
        self.enabled = enabled
        self.planner = planner
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def check_once(self) -> None:
        if not self.enabled():
            return
        try:
            result = run_once(self.desktop, self.get_settings(), self.history_path, self.clock(), self.planner)
        except OSError:
            return
        if result.moved or result.failed:
            self.on_result(result)

    def _loop(self) -> None:
        while not self._stop.is_set():
            self.check_once()
            wait = self.interval_seconds or self.get_settings().interval_minutes * 60
            if self._stop.wait(wait):
                break

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())
