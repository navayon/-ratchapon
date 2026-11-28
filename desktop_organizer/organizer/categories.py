from pathlib import Path

OTHER = ("อื่น ๆ",)

_TABLE: dict[tuple[str, ...], tuple[str, ...]] = {
    ("เอกสาร", "PDF"): (".pdf",),
    ("เอกสาร", "Word"): (".doc", ".docx"),
    ("เอกสาร", "Excel"): (".xls", ".xlsx", ".csv"),
    ("เอกสาร", "PowerPoint"): (".ppt", ".pptx"),
    ("เอกสาร", "ข้อความ"): (".txt", ".md"),
    ("รูปภาพ",): (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"),
    ("งานออกแบบ",): (".psd", ".ai"),
    ("วิดีโอ",): (".mp4", ".mkv", ".avi", ".mov"),
    ("เพลง",): (".mp3", ".wav", ".flac", ".m4a"),
    ("ไฟล์บีบอัด",): (".zip", ".rar", ".7z"),
    ("โปรแกรมติดตั้ง",): (".exe", ".msi"),
}

_BY_EXT = {ext: cat for cat, exts in _TABLE.items() for ext in exts}

VERSIONED = frozenset({"เอกสาร", "งานออกแบบ"})
SKIP_EXTENSIONS = frozenset({".lnk", ".url", ".crdownload", ".part", ".tmp", ".ini"})


def category_for(path: Path) -> tuple[str, ...]:
    return _BY_EXT.get(path.suffix.lower(), OTHER)
