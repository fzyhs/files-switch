import os
import subprocess

from pdf2docx import Converter

from config import ALLOWED_CONVERSIONS, LIBREOFFICE_PATH


class ConversionError(Exception):
    pass


def validate_file(filename: str, conversion_type: str) -> str:
    """校验文件扩展名是否匹配转换类型，返回输出扩展名。"""
    if conversion_type not in ALLOWED_CONVERSIONS:
        raise ConversionError(f"不支持的转换类型: {conversion_type}")

    config = ALLOWED_CONVERSIONS[conversion_type]
    ext = os.path.splitext(filename)[1].lower()
    allowed = config["input_ext"]
    if isinstance(allowed, str):
        allowed = [allowed]
    if ext not in allowed:
        raise ConversionError(
            f"文件格式不匹配，需要 {'/'.join(allowed)} 格式的文件"
        )
    return config["output_ext"]


def convert_libreoffice(input_path: str, output_dir: str) -> str:
    """使用 LibreOffice headless 转换为 PDF。"""
    cmd = [
        LIBREOFFICE_PATH,
        "--headless",
        "--convert-to", "pdf",
        "--outdir", output_dir,
        input_path,
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    if result.returncode != 0:
        raise ConversionError(
            f"LibreOffice 转换失败: {result.stderr.decode(errors='replace')}"
        )

    output_name = os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
    output_path = os.path.join(output_dir, output_name)
    if not os.path.exists(output_path):
        raise ConversionError("转换输出文件未找到")
    return output_path


def convert_pdf_to_word(input_path: str, output_dir: str) -> str:
    """使用 pdf2docx 将 PDF 转换为 Word。"""
    output_name = os.path.splitext(os.path.basename(input_path))[0] + ".docx"
    output_path = os.path.join(output_dir, output_name)

    cv = Converter(input_path)
    try:
        cv.convert(output_path)
    finally:
        cv.close()

    if not os.path.exists(output_path):
        raise ConversionError("PDF 转 Word 失败")
    return output_path


def convert(input_path: str, output_dir: str, conversion_type: str) -> str:
    """转换调度器：根据类型调用对应的转换引擎。"""
    if conversion_type in ("word-to-pdf", "excel-to-pdf"):
        return convert_libreoffice(input_path, output_dir)
    elif conversion_type == "pdf-to-word":
        return convert_pdf_to_word(input_path, output_dir)
    else:
        raise ConversionError(f"不支持的转换类型: {conversion_type}")
