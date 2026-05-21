import os

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
CLEANUP_INTERVAL = 3600  # 1 小时

ALLOWED_CONVERSIONS = {
    "word-to-pdf": {"input_ext": [".docx", ".doc"], "output_ext": ".pdf"},
    "pdf-to-word": {"input_ext": [".pdf"], "output_ext": ".docx"},
    "excel-to-pdf": {"input_ext": [".xlsx", ".xls"], "output_ext": ".pdf"},
}

if os.name == "nt":
    _default_lo = r"C:\Program Files\LibreOffice\program\soffice.exe"
else:
    _default_lo = "soffice"

LIBREOFFICE_PATH = os.environ.get("LIBREOFFICE_PATH", _default_lo)
