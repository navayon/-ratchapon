from pathlib import Path

from organizer.categories import category_for


def test_pdf_upper_case():
    assert category_for(Path("รายงาน.PDF")) == ("เอกสาร", "PDF")


def test_docx():
    assert category_for(Path("Report.DOCX")) == ("เอกสาร", "Word")


def test_psd():
    assert category_for(Path("a.psd")) == ("งานออกแบบ",)


def test_exe():
    assert category_for(Path("setup.exe")) == ("โปรแกรมติดตั้ง",)


def test_no_extension():
    assert category_for(Path("README")) == ("อื่น ๆ",)


def test_dotfile():
    assert category_for(Path(".gitignore")) == ("อื่น ๆ",)
