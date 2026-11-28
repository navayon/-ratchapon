import os
import time
from pathlib import Path

from organizer.planner import Move, build_plan
from organizer.settings import Settings
from organizer.versions import old_name

NOW = time.mktime((2026, 11, 28, 12, 0, 0, 0, 0, -1))
DAY = 86400


def mk(dir_: Path, name: str, age_days: float) -> Path:
    dir_.mkdir(parents=True, exist_ok=True)
    p = dir_ / name
    p.write_text("x")
    os.utime(p, (NOW - age_days * DAY, NOW - age_days * DAY))
    return p


def plan(tmp_path):
    return build_plan(tmp_path, NOW, Settings())


def test_recent_file_not_moved(tmp_path):
    mk(tmp_path, "x.pdf", 1 / 24)
    assert plan(tmp_path) == []


def test_old_pdf_moved_to_category(tmp_path):
    src = mk(tmp_path, "x.pdf", 5)
    assert plan(tmp_path) == [Move(src, tmp_path / "Organized/เอกสาร/PDF/x.pdf")]


def test_skips_lnk_folders_hidden_and_partial(tmp_path):
    mk(tmp_path, "a.lnk", 9)
    mk(tmp_path, "desktop.ini", 9)
    mk(tmp_path, "x.crdownload", 9)
    mk(tmp_path, ".hidden.pdf", 9)
    (tmp_path / "folder").mkdir()
    assert plan(tmp_path) == []


def test_future_mtime_not_moved(tmp_path):
    mk(tmp_path, "x.pdf", -1)
    assert plan(tmp_path) == []


def test_no_extension_goes_to_other(tmp_path):
    src = mk(tmp_path, "README", 5)
    assert plan(tmp_path) == [Move(src, tmp_path / "Organized/อื่น ๆ/README")]


def test_older_duplicate_on_desktop_goes_to_old_folder(tmp_path):
    new = mk(tmp_path, "r.docx", 4)
    old = mk(tmp_path, "r (1).docx", 10)
    base = tmp_path / "Organized/เอกสาร/Word"
    moves = plan(tmp_path)
    assert Move(new, base / "r.docx") in moves
    assert Move(old, base / "เก่า" / old_name(old, NOW - 10 * DAY)) in moves
    assert len(moves) == 2


def test_existing_category_file_demoted(tmp_path):
    base = tmp_path / "Organized/เอกสาร/Word"
    existing = mk(base, "r.docx", 20)
    new = mk(tmp_path, "r.docx", 5)
    moves = plan(tmp_path)
    demote = Move(existing, base / "เก่า" / old_name(existing, NOW - 20 * DAY))
    assert moves == [demote, Move(new, base / "r.docx")]


def test_desktop_file_older_than_category_file_goes_to_old(tmp_path):
    base = tmp_path / "Organized/เอกสาร/Word"
    mk(base, "r.docx", 2)
    old = mk(tmp_path, "r (1).docx", 9)
    assert plan(tmp_path) == [Move(old, base / "เก่า" / old_name(old, NOW - 9 * DAY))]


def test_three_versions(tmp_path):
    mk(tmp_path, "r.docx", 4)
    mk(tmp_path, "r (1).docx", 6)
    mk(tmp_path, "r (2).docx", 8)
    moves = plan(tmp_path)
    assert sum("เก่า" in str(m.dest) for m in moves) == 2


def test_images_not_versioned(tmp_path):
    a = mk(tmp_path, "a.png", 5)
    b = mk(tmp_path, "a (1).png", 6)
    base = tmp_path / "Organized/รูปภาพ"
    assert set(plan(tmp_path)) == {Move(a, base / "a.png"), Move(b, base / "a (1).png")}


def test_thai_upper_ext_versions(tmp_path):
    mk(tmp_path, "รายงาน.PDF", 4)
    mk(tmp_path, "รายงาน (1).PDF", 6)
    assert sum("เก่า" in str(m.dest) for m in plan(tmp_path)) == 1


def test_skips_office_lock_files(tmp_path):
    mk(tmp_path, "~$report.docx", 9)
    assert plan(tmp_path) == []


def test_folders_untouched_by_default(tmp_path):
    d = tmp_path / "งานครู"
    d.mkdir()
    os.utime(d, (NOW - 9 * DAY, NOW - 9 * DAY))
    assert plan(tmp_path) == []


def test_old_folder_moved_when_enabled(tmp_path):
    d = tmp_path / "งานครู"
    d.mkdir()
    os.utime(d, (NOW - 9 * DAY, NOW - 9 * DAY))
    moves = build_plan(tmp_path, NOW, Settings(merge_old_folders=True))
    assert moves == [Move(d, tmp_path / "Organized/โฟลเดอร์เดิม/โฟลเดอร์ว่าง/งานครู")]


def test_recent_and_organized_folders_not_moved_when_enabled(tmp_path):
    (tmp_path / "ใหม่").mkdir()
    org = tmp_path / "Organized"
    org.mkdir()
    os.utime(org, (NOW - 9 * DAY, NOW - 9 * DAY))
    assert build_plan(tmp_path, NOW, Settings(merge_old_folders=True)) == []


def test_quick_folder_never_merged(tmp_path):
    d = tmp_path / "ด่วน"
    d.mkdir()
    os.utime(d, (NOW - 9 * DAY, NOW - 9 * DAY))
    assert build_plan(tmp_path, NOW, Settings(merge_old_folders=True)) == []


def test_old_folder_goes_to_topic_group(tmp_path):
    d = tmp_path / "แผนการสอน"
    d.mkdir()
    (d / "a.txt").write_text("x")
    os.utime(d, (NOW - 9 * DAY, NOW - 9 * DAY))
    moves = build_plan(tmp_path, NOW, Settings(merge_old_folders=True))
    assert moves == [Move(d, tmp_path / "Organized/โฟลเดอร์เดิม/งานสอน/แผนการสอน")]


from organizer.planner import build_dated_plan  # noqa: E402


def test_dated_plan_year_month_day(tmp_path):
    ts = time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1))
    p = tmp_path / "รูปกลุ่ม.jpg"
    p.write_text("x")
    os.utime(p, (ts, ts))
    moves = build_dated_plan(tmp_path, NOW, Settings())
    assert moves == [Move(p, tmp_path / "2026/11/20/รูปกลุ่ม.jpg")]


def test_dated_plan_skips_recent_partial_and_folders(tmp_path):
    mk(tmp_path, "new.pdf", 1 / 48)
    mk(tmp_path, "x.crdownload", 5)
    (tmp_path / "2026").mkdir()
    assert build_dated_plan(tmp_path, NOW, Settings()) == []
