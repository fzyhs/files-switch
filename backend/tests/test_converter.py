import pytest
from converter import validate_file, ConversionError


def test_validate_word_to_pdf_accepts_docx():
    assert validate_file("test.docx", "word-to-pdf") == ".pdf"


def test_validate_word_to_pdf_accepts_doc():
    assert validate_file("test.doc", "word-to-pdf") == ".pdf"


def test_validate_word_to_pdf_rejects_pdf():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("test.pdf", "word-to-pdf")


def test_validate_pdf_to_word_accepts_pdf():
    assert validate_file("test.pdf", "pdf-to-word") == ".docx"


def test_validate_pdf_to_word_rejects_docx():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("test.docx", "pdf-to-word")


def test_validate_excel_to_pdf_accepts_xlsx():
    assert validate_file("report.xlsx", "excel-to-pdf") == ".pdf"


def test_validate_excel_to_pdf_accepts_xls():
    assert validate_file("report.xls", "excel-to-pdf") == ".pdf"


def test_validate_excel_to_pdf_rejects_txt():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("report.txt", "excel-to-pdf")


def test_validate_rejects_unknown_conversion():
    with pytest.raises(ConversionError, match="不支持的转换类型"):
        validate_file("test.txt", "txt-to-pdf")


def test_validate_is_case_insensitive():
    assert validate_file("TEST.DOCX", "word-to-pdf") == ".pdf"
