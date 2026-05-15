"""OCR 工具，用于从文件中提取文本"""

# pylint: disable=broad-except
# pylint: disable=line-too-long

import asyncio
from enum import Enum
from pathlib import Path

import aiofiles
from docx import Document  # 添加Word文档处理库
from PyPDF2 import PdfReader
from rapidocr_onnxruntime import RapidOCR


class OcrErrorCode(Enum):
    """OCR解析错误码"""

    SUCCESS = 0
    FILE_NOT_FOUND = 1
    NO_TEXT_EXTRACTED = 2
    SAVE_FAILED = 3
    UNSUPPORTED_FORMAT = 4


class FileOcr:
    """文件OCR处理类"""

    # 全局只初始化一次 OCR，性能更好
    ocr: RapidOCR = RapidOCR()

    @staticmethod
    async def _extract_text(file_path: Path) -> str:
        """
        内部方法：提取文件文本
        :param file_path: 输入文件路径
        :return: 提取的文本字符串
        """
        loop: asyncio.AbstractEventLoop = asyncio.get_event_loop()
        full_text: str = ""

        if file_path.suffix.lower() == ".pdf":
            try:
                reader: PdfReader = await loop.run_in_executor(None, PdfReader, file_path)
                pages_text: list[str] = await loop.run_in_executor(
                    None, lambda: [page.extract_text() or "" for page in reader.pages]
                )
                full_text = "\n".join(pages_text).strip()
            except Exception:
                full_text = ""

            if not full_text:
                try:
                    result, _ = await loop.run_in_executor(None, FileOcr.ocr, str(file_path))
                    if result:
                        full_text = "\n".join(
                            [line[1] for line in result if len(line) >= 2]
                        )
                except Exception:
                    pass

        elif file_path.suffix.lower() == ".docx":
            try:
                doc = await loop.run_in_executor(None, Document, str(file_path))
                full_text = "\n".join(
                    [paragraph.text for paragraph in doc.paragraphs]
                ).strip()
            except Exception:
                pass

        elif file_path.suffix.lower() in [".png", ".jpg", ".jpeg"]:
            try:
                result, _ = await loop.run_in_executor(None, FileOcr.ocr, str(file_path))
                if result:
                    full_text = "\n".join([line[1] for line in result if len(line) >= 2])
            except Exception:
                pass

        return "".join(c for c in full_text if c.isprintable() or c in "\n\t")

    @staticmethod
    async def ocr_to_txt(file_path: str | Path, output_path: str | Path | None = None) -> OcrErrorCode:
        """
        异步提取文件文本并保存到文件，支持 PDF、图片和Word文档。
        :param file_path: 输入文件路径
        :param output_path: 输出文件路径（可选）
        :return: 错误码
        """
        file_path = Path(file_path).resolve()

        if not file_path.exists():
            return OcrErrorCode.FILE_NOT_FOUND

        supported_formats = [".pdf", ".png", ".jpg", ".jpeg", ".docx"]
        if file_path.suffix.lower() not in supported_formats:
            return OcrErrorCode.UNSUPPORTED_FORMAT

        full_text = await FileOcr._extract_text(file_path)

        if not full_text.strip():
            return OcrErrorCode.NO_TEXT_EXTRACTED

        txt_output: Path = (
            Path(output_path).resolve()
            if output_path
            else file_path.parent / f"{file_path.stem}_提取结果.txt"
        )
        try:
            async with aiofiles.open(txt_output, "w", encoding="utf-8") as f:
                await f.write(full_text)
            return OcrErrorCode.SUCCESS
        except Exception:
            return OcrErrorCode.SAVE_FAILED

    @staticmethod
    async def ocr_to_str(file_path: str | Path) -> tuple[str, OcrErrorCode]:
        """
        异步提取文件文本并直接返回字符串，支持 PDF、图片和Word文档。
        :param file_path: 输入文件路径
        :return: (提取的文本字符串, 错误码)
        """
        file_path = Path(file_path).resolve()

        if not file_path.exists():
            return "", OcrErrorCode.FILE_NOT_FOUND

        supported_formats = [".pdf", ".png", ".jpg", ".jpeg", ".docx"]
        if file_path.suffix.lower() not in supported_formats:
            return "", OcrErrorCode.UNSUPPORTED_FORMAT

        full_text = await FileOcr._extract_text(file_path)

        if not full_text.strip():
            return "", OcrErrorCode.NO_TEXT_EXTRACTED

        return full_text.strip(), OcrErrorCode.SUCCESS
