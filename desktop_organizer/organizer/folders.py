from pathlib import Path

EMPTY = "โฟลเดอร์ว่าง"
OTHER = "อื่น ๆ"

# Ordered: first group with a matching keyword wins. Editable in settings.json.
DEFAULT_GROUPS: dict[str, list[str]] = {
    "ชั่วคราว": ["new folder", "untitled", "สำเนา", "copy"],
    "งานสอน": ["สอน", "แผน", "ครู", "ปวส", "ปวช", "นักเรียน", "นักศึกษา", "หลักสูตร", "เกรด", "สอบ", "วิจัย", "สื่อ", "อบรม", "บทเรียน"],
    "งานเอกสาร": ["ราชการ", "ประเมิน", "รายงาน", "วิทยฐานะ", "หนังสือ", "เอกสาร", "doc"],
    "ไอที": ["iot", "python", "nlp", "code", "github", "web", "gpt", "โปรแกรม", "เว็บ"],
    "รูปและมีเดีย": ["img", "photo", "ภาพ", "รูป", "video", "วิดีโอ", "ppt"],
}


def _is_empty(p: Path) -> bool:
    try:
        return next(p.iterdir(), None) is None
    except OSError:
        return False


def group_for_folder(path: Path, groups: dict[str, list[str]]) -> str:
    if _is_empty(path):
        return EMPTY
    name = path.name.lower()
    for group, words in groups.items():
        if any(w.lower() in name for w in words):
            return group
    return OTHER
