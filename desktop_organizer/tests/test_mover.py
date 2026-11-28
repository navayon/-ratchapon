import shutil
from pathlib import Path

import pytest

from organizer.mover import apply_moves, undo_last
from organizer.planner import Move


def f(p: Path, text="x") -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def count(root: Path) -> int:
    return sum(1 for p in root.rglob("*") if p.is_file())


def test_moves_file_and_creates_dirs(tmp_path):
    src = f(tmp_path / "a.pdf")
    dest = tmp_path / "Organized/เอกสาร/PDF/a.pdf"
    res = apply_moves([Move(src, dest)], tmp_path / "h.json")
    assert dest.exists() and not src.exists() and len(res.moved) == 1


def test_name_clash_appends_number(tmp_path):
    src = f(tmp_path / "a.pdf", "new")
    dest = f(tmp_path / "O/a.pdf", "old")
    res = apply_moves([Move(src, dest)], tmp_path / "h.json")
    assert dest.read_text() == "old"
    assert (tmp_path / "O/a (1).pdf").read_text() == "new"
    assert res.moved[0].dest.name == "a (1).pdf"


def test_failure_does_not_stop_batch(tmp_path, monkeypatch):
    a, b = f(tmp_path / "a.pdf"), f(tmp_path / "b.pdf")
    real = shutil.move
    calls = {"n": 0}

    def flaky(s, d):
        calls["n"] += 1
        if calls["n"] == 1:
            raise PermissionError("locked")
        return real(s, d)

    monkeypatch.setattr(shutil, "move", flaky)
    res = apply_moves([Move(a, tmp_path / "O/a.pdf"), Move(b, tmp_path / "O/b.pdf")], tmp_path / "h.json")
    assert len(res.failed) == 1 and len(res.moved) == 1
    assert a.exists() and (tmp_path / "O/b.pdf").exists()


def test_nothing_ever_deleted(tmp_path):
    d = tmp_path / "d"
    a = f(d / "a.pdf")
    f(d / "O/a.pdf")
    before = count(d)
    apply_moves([Move(a, d / "O/a.pdf")], tmp_path / "h.json")
    assert count(d) == before


def test_undo_restores(tmp_path):
    src = f(tmp_path / "a.pdf")
    h = tmp_path / "h.json"
    apply_moves([Move(src, tmp_path / "O/a.pdf")], h)
    assert undo_last(h) == (1, 0)
    assert src.exists()


def test_undo_skips_missing_file(tmp_path):
    a, b = f(tmp_path / "a.pdf"), f(tmp_path / "b.pdf")
    h = tmp_path / "h.json"
    res = apply_moves([Move(a, tmp_path / "O/a.pdf"), Move(b, tmp_path / "O/b.pdf")], h)
    res.moved[0].dest.unlink()
    assert undo_last(h) == (1, 1)


def test_undo_src_taken(tmp_path):
    src = f(tmp_path / "a.pdf", "orig")
    h = tmp_path / "h.json"
    apply_moves([Move(src, tmp_path / "O/a.pdf")], h)
    f(src, "newer")
    assert undo_last(h) == (1, 0)
    assert src.read_text() == "newer" and (tmp_path / "a (1).pdf").read_text() == "orig"


def test_undo_with_empty_history(tmp_path):
    assert undo_last(tmp_path / "h.json") == (0, 0)


def test_undo_removes_batch(tmp_path):
    src = f(tmp_path / "a.pdf")
    h = tmp_path / "h.json"
    apply_moves([Move(src, tmp_path / "O/a.pdf")], h)
    undo_last(h)
    assert undo_last(h) == (0, 0)


def test_undo_restores_folder(tmp_path):
    d = tmp_path / "งานครู"
    f(d / "inner.txt")
    h = tmp_path / "h.json"
    apply_moves([Move(d, tmp_path / "O/งานครู")], h)
    assert undo_last(h) == (1, 0)
    assert (d / "inner.txt").exists()
