from organizer.folders import DEFAULT_GROUPS, group_for_folder


def mkdir(tmp_path, name, with_file=True):
    d = tmp_path / name
    d.mkdir()
    if with_file:
        (d / "x.txt").write_text("x")
    return d


def test_empty_folder(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "สอน ปวส.2", with_file=False), DEFAULT_GROUPS) == "โฟลเดอร์ว่าง"


def test_temp_names_beat_other_rules(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "New folder (3)"), DEFAULT_GROUPS) == "ชั่วคราว"


def test_teaching(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "สอน ปวส.2"), DEFAULT_GROUPS) == "งานสอน"


def test_it_case_insensitive(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "IOT"), DEFAULT_GROUPS) == "ไอที"
    assert group_for_folder(mkdir(tmp_path, "python-10-xyz"), DEFAULT_GROUPS) == "ไอที"


def test_unmatched_goes_to_other(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "Archive (4)"), DEFAULT_GROUPS) == "อื่น ๆ"


def test_custom_groups(tmp_path):
    assert group_for_folder(mkdir(tmp_path, "tax2569"), {"ภาษี": ["tax"]}) == "ภาษี"
