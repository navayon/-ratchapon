# Desktop Organizer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Windows tray app that, in the background, moves desktop files older than a delay into category folders, keeps only the newest version of same-named documents in the category, and ships as Setup.exe.

**Architecture:** Pure-logic modules (`categories`, `versions`, `planner`, `settings`) produce a list of `Move`s; `mover` applies them (never deletes/overwrites) and records history for undo; `watcher` runs the cycle hourly; `tray`/`ui` are thin Tkinter/pystray shells. All logic is unit-tested on Linux with temp dirs and an injected clock; GUI/installer are built by GitHub Actions on Windows.

**Tech Stack:** Python 3.11, Tkinter, pystray + Pillow, pytest, PyInstaller, Inno Setup, GitHub Actions (windows-latest).

**Spec:** `docs/superpowers/specs/2026-11-28-desktop-organizer-design.md`

## Global Constraints

- Code lives in new folder `desktop_organizer/` (package `organizer/`, tests `tests/`); do not touch the existing Django files.
- **Never delete files; never overwrite.** Only move; name clash at destination → append ` (1)`, ` (2)`.
- Windows 10/11 only; desktop path comes from the Windows API (OneDrive-aware); fallback `~/Desktop` off Windows.
- Default delay 3 days (`delay_hours=72`), allowed 1 hour – 30 days; check interval 60 minutes; start with Windows default on.
- Destination root `Desktop\Organized\<หมวด>\`; old versions in `<หมวด>\เก่า\` named `ชื่อ_เก่า_YYYY-MM-DD.ext` (date = file's mtime).
- Categories: เอกสาร (`PDF`/`Word`/`Excel`/`PowerPoint`/`ข้อความ`), รูปภาพ, งานออกแบบ (psd, ai), วิดีโอ, เพลง, ไฟล์บีบอัด, โปรแกรมติดตั้ง (exe, msi), อื่น ๆ.
- Skip: folders, `.lnk`, `.url`, hidden/system files, `desktop.ini`, the `Organized` folder, partial downloads (`.crdownload`, `.part`, `.tmp`).
- Version grouping applies only to เอกสาร and งานออกแบบ; "same document" = same extension and same name after stripping trailing ` (n)`, ` - Copy`, ` - สำเนา`, `_copy`.
- Folders the user made stay untouched.
- UI text in Thai. History at `%APPDATA%\DesktopOrganizer\history.json`, settings at `%APPDATA%\DesktopOrganizer\settings.json`.
- Spec mandates GitHub Actions for the build; pushing needs the Claude GitHub App installed on the repo (currently 403) — do not block on it, commit locally.

## Review Focus

1. Thai/Unicode and mixed-case names (`รายงาน.PDF`, `Report.DOCX`) must categorise and version correctly. → Task 1, 3
2. File with no extension, or only a dot-prefixed name, goes to อื่น ๆ without crashing. → Task 1
3. File whose mtime is in the future (clock skew) is not treated as old and not crashing. → Task 4
4. Undo when a moved file was since renamed/deleted by the user: skip it, undo the rest, report the count. → Task 5
5. Three or more versions of one document, or the old-name already exists in `เก่า` → all but newest go to `เก่า`, no overwrite. → Task 3, 4

---

### Task 1: Scaffold + categories

**Files:**
- Create: `desktop_organizer/pytest.ini` (`[pytest]` `pythonpath = .`), `desktop_organizer/requirements.txt` (`pystray`, `Pillow`, `pytest`, `pyinstaller`), `desktop_organizer/organizer/__init__.py`, `desktop_organizer/organizer/categories.py`
- Test: `desktop_organizer/tests/test_categories.py`

**Interfaces:**
- Produces: `category_for(path: Path) -> tuple[str, ...]` (e.g. `("เอกสาร", "PDF")`, `("รูปภาพ",)`); `VERSIONED: frozenset[str]` = `{"เอกสาร", "งานออกแบบ"}`; `SKIP_EXTENSIONS: frozenset[str]` (`.lnk .url .crdownload .part .tmp .ini`)

- [ ] **Step 1: Write failing tests** — `test_pdf_upper_case`: `category_for(Path("รายงาน.PDF")) == ("เอกสาร","PDF")`; `test_docx`→`("เอกสาร","Word")`; `test_psd`→`("งานออกแบบ",)`; `test_exe`→`("โปรแกรมติดตั้ง",)`; `test_no_extension`: `Path("README")` → `("อื่น ๆ",)`; `test_dotfile`: `Path(".gitignore")` → `("อื่น ๆ",)`.
- [ ] **Step 2: Run** `cd desktop_organizer && pytest tests/test_categories.py -v` → FAIL (import error).
- [ ] **Step 3: Implement** the table in `categories.py` per Global Constraints (extension lookup on `path.suffix.lower()`; extensions per category: PDF `.pdf`; Word `.doc .docx`; Excel `.xls .xlsx .csv`; PowerPoint `.ppt .pptx`; ข้อความ `.txt .md`; รูปภาพ `.jpg .jpeg .png .gif .webp .bmp .svg`; วิดีโอ `.mp4 .mkv .avi .mov`; เพลง `.mp3 .wav .flac .m4a`; ไฟล์บีบอัด `.zip .rar .7z`).
- [ ] **Step 4: Run** same command → PASS.
- [ ] **Step 5: Commit** `git add desktop_organizer && git commit -m "feat(organizer): scaffold and categories"`

### Task 2: Settings

**Files:** Create `organizer/settings.py`; Test `tests/test_settings.py`

**Interfaces:**
- Produces: `@dataclass Settings(delay_hours: int = 72, interval_minutes: int = 60, start_with_windows: bool = True, merge_old_folders: bool = False)`; `load_settings(path: Path) -> Settings` (missing/corrupt file → defaults); `save_settings(s: Settings, path: Path) -> None`; `app_data_dir() -> Path` (`%APPDATA%\DesktopOrganizer`, fallback `~/.desktop_organizer`, created on call).

- [ ] **Step 1: Failing tests:** `test_defaults_when_missing` (`delay_hours == 72`); `test_roundtrip` (save `Settings(delay_hours=24)` then load → 24); `test_corrupt_json_gives_defaults`; `test_delay_clamped`: file with `delay_hours: 0` loads as 1, `99999` loads as 720.
- [ ] **Step 2: Run** `pytest tests/test_settings.py -v` → FAIL.
- [ ] **Step 3: Implement** with `json`; clamp `delay_hours` to 1–720 on load.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(organizer): settings`.

### Task 3: Version grouping

**Files:** Create `organizer/versions.py`; Test `tests/test_versions.py`

**Interfaces:**
- Consumes: nothing from earlier tasks beyond stdlib.
- Produces: `@dataclass(frozen=True) FileInfo(path: Path, mtime: float)`; `group_key(path: Path) -> str` (lowercased stem stripped of suffixes + lowercased ext); `split_versions(files: list[FileInfo]) -> tuple[FileInfo, list[FileInfo]]` (newest by mtime, rest oldest-last; tie → keep the first in input order); `old_name(path: Path, mtime: float) -> str` → `"<stem>_เก่า_YYYY-MM-DD<ext>"` (date from local time of `mtime`).

- [ ] **Step 1: Failing tests:** `test_group_key_strips_suffixes`: `รายงาน.docx`, `รายงาน (1).docx`, `รายงาน - Copy.docx`, `รายงาน - สำเนา.DOCX` all have equal keys; `test_different_ext_different_key` (`a.docx` vs `a.pdf`); `test_split_three_versions` (mtimes 3,1,2 → newest is the 3, olds `[2,1]`); `test_split_tie_keeps_first`; `test_old_name`: `old_name(Path("รายงาน.docx"), <2026-11-20 12:00 local>) == "รายงาน_เก่า_2026-11-20.docx"`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** — suffix stripping via one compiled regex applied repeatedly to the stem (case-insensitive).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(organizer): version grouping`.

### Task 4: Planner

**Files:** Create `organizer/planner.py`; Test `tests/test_planner.py`

**Interfaces:**
- Consumes: `category_for`, `VERSIONED`, `SKIP_EXTENSIONS` (Task 1); `Settings` (Task 2); `FileInfo`, `group_key`, `split_versions`, `old_name` (Task 3).
- Produces: `@dataclass(frozen=True) Move(src: Path, dest: Path)`; `build_plan(desktop: Path, now: float, settings: Settings) -> list[Move]` — scans `desktop` (top level only) and `desktop/Organized/**` for version peers, performs no filesystem changes. Destination is `desktop/Organized/<cat>[/<sub>]/<name>`; old versions go to `<cat>[/<sub>]/เก่า/<old_name>`; existing files in the category that lose to a newer desktop file also get a Move into `เก่า`.

- [ ] **Step 1: Failing tests** (use `tmp_path`, set mtimes with `os.utime`, `now` a fixed float):
  `test_recent_file_not_moved` (file 1h old, delay 72h → `[]`); `test_old_pdf_moved_to_category` (→ dest `Organized/เอกสาร/PDF/x.pdf`); `test_skips_lnk_folders_hidden_and_partial` (`a.lnk`, a subfolder, `desktop.ini`, `x.crdownload` → `[]`); `test_future_mtime_not_moved` (mtime = now+1 day → `[]`); `test_older_duplicate_on_desktop_goes_to_old_folder` (`r.docx` newer, `r (1).docx` older, both eligible → newer to `เอกสาร/Word/r.docx`, older to `เอกสาร/Word/เก่า/r (1)_เก่า_<date>.docx`); `test_existing_category_file_demoted` (category already has older `r.docx`, new desktop `r.docx` eligible → Move of the old one into `เก่า`, and the desktop one into the category); `test_three_versions`; `test_images_not_versioned` (`a.png` and `a (1).png` both go to รูปภาพ normally).
- [ ] **Step 2: Run** `pytest tests/test_planner.py -v` → FAIL.
- [ ] **Step 3: Implement `build_plan`**: gather eligible desktop files (`now - mtime >= delay_hours*3600` and `mtime <= now`), apply skip rules, then for VERSIONED categories group with category-folder peers by `group_key`+category and use `split_versions`; the newest of a group stays/goes to the category, others go to `เก่า`. Do not emit a Move whose src == dest.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(organizer): planner`.

### Task 5: Mover + undo

**Files:** Create `organizer/mover.py`; Test `tests/test_mover.py`

**Interfaces:**
- Consumes: `Move` (Task 4).
- Produces: `@dataclass MoveResult(moved: list[Move], failed: list[tuple[Move, str]])` where `moved[i].dest` is the *actual* destination used; `unique_path(p: Path) -> Path`; `apply_moves(moves: list[Move], history_path: Path) -> MoveResult` (creates parent dirs, never overwrites, catches `OSError` per file, appends one batch to history JSON); `undo_last(history_path: Path) -> tuple[int, int]` returning `(restored, skipped)` and removing that batch from history.

- [ ] **Step 1: Failing tests:** `test_moves_file_and_creates_dirs`; `test_name_clash_appends_number` (dest exists → `x (1).pdf`, original dest untouched); `test_failure_does_not_stop_batch` (monkeypatch `shutil.move` to raise `PermissionError` for the first file → second still moved, `failed` has 1); `test_nothing_ever_deleted` (count of files before == after); `test_undo_restores`; `test_undo_skips_missing_file` (user deleted a moved file → `(restored=1, skipped=1)`); `test_undo_src_taken` (original path now occupied → restored with `(1)` suffix); `test_undo_with_empty_history` → `(0, 0)`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** with `shutil.move`; history is a JSON list of batches, each a list of `{"src","dest"}` strings; undo reverses the last batch in reverse order.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(organizer): mover and undo`.

### Task 6: Watcher cycle

**Files:** Create `organizer/watcher.py`, `organizer/desktop.py`; Test `tests/test_watcher.py`

**Interfaces:**
- Consumes: `build_plan`, `apply_moves`, `Settings`, `MoveResult`.
- Produces: `run_once(desktop: Path, settings: Settings, history_path: Path, now: float) -> MoveResult`; `class Watcher(desktop: Path, get_settings: Callable[[], Settings], history_path: Path, on_result: Callable[[MoveResult], None])` with `start()` (daemon thread, runs `run_once` immediately then every `interval_minutes`, calls `on_result` only if something moved or failed) and `stop()`; `desktop_dir() -> Path` in `desktop.py` (Windows: `SHGetKnownFolderPath(FOLDERID_Desktop)` via ctypes; otherwise `Path.home()/"Desktop"`).

- [ ] **Step 1: Failing tests:** `test_run_once_moves_old_files` (end-to-end on `tmp_path`: old `a.pdf` ends in `Organized/เอกสาร/PDF/`); `test_run_once_idempotent` (second call moves nothing); `test_watcher_notifies_only_when_changes` (Watcher with `interval_minutes` patched small/injectable `sleep`; empty desktop → `on_result` not called; add old file → called once); `test_stop_ends_thread`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**; make the wait injectable (`threading.Event.wait`) so tests run fast.
- [ ] **Step 4: Run** → PASS; also run full `pytest` → all PASS.
- [ ] **Step 5: Commit** `feat(organizer): watcher`.

### Task 7: Tray app and windows (Windows-only shell)

**Files:** Create `organizer/ui.py`, `organizer/tray.py`, `organizer/startup.py`, `organizer/app.py`, `main.py`; Test `tests/test_startup.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `startup.set_start_with_windows(enabled: bool, exe_path: str, registry=winreg_like) -> None` (writes/removes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\DesktopOrganizer`; registry object injected so it is testable on Linux with a fake); `app.main() -> None` (build `Watcher`, tray icon with menu: จัดระเบียบตอนนี้ / ดูตัวอย่าง / ย้อนกลับ / ตั้งค่า / ออก; toast via `icon.notify("ย้าย N ไฟล์")`); `ui.SettingsWindow` (delay hours, interval, start-with-Windows, merge-old-folders); `ui.PreviewWindow` (table: ไฟล์ → ปลายทาง, buttons จัดระเบียบ / ยกเลิก, built from `build_plan` with `delay_hours=0` override).

- [ ] **Step 1: Failing tests** for `startup`: `test_enable_writes_run_key` and `test_disable_removes_key` using a fake registry recording calls.
- [ ] **Step 2: Run** `pytest tests/test_startup.py -v` → FAIL.
- [ ] **Step 3: Implement** `startup.py`, then `ui.py`, `tray.py`, `app.py`, `main.py` (Thai labels; single-instance guard via a named mutex or lock file). Keep logic out of the UI: call `build_plan`, `apply_moves`, `undo_last` only.
- [ ] **Step 4: Verify** `pytest` all PASS and `python -m py_compile organizer/*.py main.py` succeeds. GUI behaviour cannot be run here; state this in the hand-off.
- [ ] **Step 5: Commit** `feat(organizer): tray app and windows`.

### Task 8: Installer, CI build, README

**Files:** Create `desktop_organizer/installer/setup.iss`, `.github/workflows/build-windows.yml`, `desktop_organizer/README.md` (Thai)

**Interfaces:** Consumes `main.py`. Produces artifact `DesktopOrganizer-Setup.exe`.

- [ ] **Step 1: Write `setup.iss`**: per-user install (`PrivilegesRequired=lowest`), app name `Desktop Organizer`, Start Menu shortcut, optional task "เปิดพร้อม Windows" checked by default, uninstaller; source is `dist\DesktopOrganizer.exe`.
- [ ] **Step 2: Write workflow** (trigger `push` to `desktop_organizer/**` and `workflow_dispatch`): `windows-latest`, set up Python 3.11, `pip install -r desktop_organizer/requirements.txt`, run `pytest`, `pyinstaller --noconsole --onefile --name DesktopOrganizer desktop_organizer/main.py`, install Inno Setup (`choco install innosetup -y`), run `iscc desktop_organizer/installer/setup.iss`, upload the Setup.exe with `actions/upload-artifact`.
- [ ] **Step 3: Write README** in Thai: what it does, how it decides old/new, where history/settings live, how to download Setup.exe from Actions, how to undo.
- [ ] **Step 4: Verify** the YAML parses (`python -c "import yaml,sys;yaml.safe_load(open('.github/workflows/build-windows.yml'))"`) and the final full `pytest` passes.
- [ ] **Step 5: Commit** `feat(organizer): installer, CI, docs`.

---

## Self-Review

- **Spec coverage:** background hourly watcher (T6, T7), delay 3 days (T2, T4), skips (T1, T4), categories (T1), versions + `เก่า` naming (T3, T4), never delete/overwrite (T5), undo + notifications (T5, T7), settings window / merge-old-folders switch / start with Windows (T2, T7), installer + CI (T8), existing folders untouched (T4 scans files only). Merge-old-folders is a stored setting; wiring it to move folders is *not* implemented in the plan beyond the toggle (spec lists it only as a future option) — keep the toggle disabled in the UI.
- **Types:** `FileInfo`, `Move`, `MoveResult`, `Settings` names/signatures are identical across tasks.
- **Proportion:** plan carries signatures, test names and spec values; bodies left to the implementer.
