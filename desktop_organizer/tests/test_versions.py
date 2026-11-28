import time
from pathlib import Path

from organizer.versions import FileInfo, group_key, old_name, split_versions


def test_group_key_strips_suffixes():
    names = ["รายงาน.docx", "รายงาน (1).docx", "รายงาน - Copy.docx", "รายงาน - สำเนา.DOCX", "รายงาน_copy.docx"]
    assert len({group_key(Path(n)) for n in names}) == 1


def test_different_ext_different_key():
    assert group_key(Path("a.docx")) != group_key(Path("a.pdf"))


def test_split_three_versions():
    fs = [FileInfo(Path("a"), 3), FileInfo(Path("b"), 1), FileInfo(Path("c"), 2)]
    newest, olds = split_versions(fs)
    assert newest.mtime == 3
    assert [f.mtime for f in olds] == [2, 1]


def test_split_tie_keeps_first():
    a, b = FileInfo(Path("a"), 5), FileInfo(Path("b"), 5)
    newest, olds = split_versions([a, b])
    assert newest is a and olds == [b]


def test_old_name():
    ts = time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1))
    assert old_name(Path("รายงาน.docx"), ts) == "รายงาน_เก่า_2026-11-20.docx"
