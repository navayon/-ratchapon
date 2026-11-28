import json

from organizer.settings import Settings, load_settings, save_settings


def test_defaults_when_missing(tmp_path):
    assert load_settings(tmp_path / "nope.json").delay_hours == 72


def test_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    save_settings(Settings(delay_hours=24), p)
    assert load_settings(p).delay_hours == 24


def test_corrupt_json_gives_defaults(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{not json", encoding="utf-8")
    assert load_settings(p) == Settings()


def test_delay_clamped(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"delay_hours": 0}), encoding="utf-8")
    assert load_settings(p).delay_hours == 1
    p.write_text(json.dumps({"delay_hours": 99999}), encoding="utf-8")
    assert load_settings(p).delay_hours == 720


def test_auto_arrange_icons_default_on_and_roundtrip(tmp_path):
    assert Settings().auto_arrange_icons is True
    p = tmp_path / "s.json"
    save_settings(Settings(auto_arrange_icons=False), p)
    assert load_settings(p).auto_arrange_icons is False


def test_downloads_and_quick_folder_defaults():
    s = Settings()
    assert s.watch_downloads is True and s.quick_folder is True


def test_folder_groups_default_and_custom(tmp_path):
    assert "งานสอน" in Settings().folder_groups
    p = tmp_path / "s.json"
    save_settings(Settings(folder_groups={"ภาษี": ["tax"]}), p)
    assert load_settings(p).folder_groups == {"ภาษี": ["tax"]}
    p.write_text(json.dumps({"folder_groups": "bad"}), encoding="utf-8")
    assert "งานสอน" in load_settings(p).folder_groups


def test_line_defaults():
    s = Settings()
    assert s.watch_line is True and s.line_folder == ""
