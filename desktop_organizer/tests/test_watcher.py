import os
import time

from organizer.settings import Settings
from organizer.watcher import Watcher, run_once

NOW = time.time()


def old_file(d, name):
    p = d / name
    p.write_text("x")
    os.utime(p, (NOW - 5 * 86400, NOW - 5 * 86400))
    return p


def test_run_once_moves_old_files(tmp_path):
    old_file(tmp_path, "a.pdf")
    res = run_once(tmp_path, Settings(), tmp_path / "h.json", NOW)
    assert len(res.moved) == 1
    assert (tmp_path / "Organized/เอกสาร/PDF/a.pdf").exists()


def test_run_once_idempotent(tmp_path):
    old_file(tmp_path, "a.pdf")
    run_once(tmp_path, Settings(), tmp_path / "h.json", NOW)
    assert run_once(tmp_path, Settings(), tmp_path / "h.json", NOW).moved == []


def test_watcher_notifies_only_when_changes(tmp_path):
    seen = []
    w = Watcher(tmp_path, Settings, tmp_path / "h.json", seen.append, clock=lambda: NOW)
    w.check_once()
    assert seen == []
    old_file(tmp_path, "a.pdf")
    w.check_once()
    assert len(seen) == 1


def test_stop_ends_thread(tmp_path):
    w = Watcher(tmp_path, Settings, tmp_path / "h.json", lambda r: None, interval_seconds=0.05)
    w.start()
    time.sleep(0.15)
    w.stop()
    assert not w.is_running()


def test_check_once_survives_missing_desktop(tmp_path):
    w = Watcher(tmp_path / "gone", Settings, tmp_path / "h.json", lambda r: None)
    w.check_once()  # must not raise


def test_disabled_watcher_moves_nothing(tmp_path):
    old_file(tmp_path, "a.pdf")
    seen = []
    w = Watcher(tmp_path, Settings, tmp_path / "h.json", seen.append, clock=lambda: NOW, enabled=lambda: False)
    w.check_once()
    assert seen == [] and (tmp_path / "a.pdf").exists()


def test_run_once_with_custom_planner(tmp_path):
    from organizer.planner import build_dated_plan

    old_file(tmp_path, "a.pdf")
    res = run_once(tmp_path, Settings(), tmp_path / "h.json", NOW, planner=build_dated_plan)
    assert len(res.moved) == 1 and res.moved[0].dest.parents[3] == tmp_path
