import os
import io
from pathlib import Path
from typing import Optional, Tuple
from docx import Document as DocxDocument
import pdfplumber


class FileParser:
    OCR_AVAILABLE = False
    OCR_LANG = 'chi_sim+eng'

    @classmethod
    def _check_ocr_available(cls):
        try:
            import pytesseract
            from PIL import Image
            from pdf2image import convert_from_path
            cls.OCR_AVAILABLE = True
            return True
        except ImportError:
            cls.OCR_AVAILABLE = False
            return False

    @staticmethod
    def parse(file_path: str) -> Tuple[str, str]:
        ext = Path(file_path).suffix.lower()
        if ext == '.docx':
            return FileParser._parse_docx(file_path)
        elif ext == '.doc':
            return FileParser._parse_doc(file_path)
        elif ext == '.pdf':
            return FileParser._parse_pdf(file_path)
        elif ext == '.txt':
            return FileParser._parse_txt(file_path)
        else:
            raise ValueError(f"不支持的文件类型: {ext}")

    @staticmethod
    def _parse_docx(file_path: str) -> Tuple[str, str]:
        doc = DocxDocument(file_path)
        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_parts.append(cell.text.strip())
        content = '\n'.join(text_parts)
        title = os.path.splitext(os.path.basename(file_path))[0]
        if doc.paragraphs and doc.paragraphs[0].text.strip():
            title = doc.paragraphs[0].text.strip()[:200]
        return title, content

    @staticmethod
    def _parse_doc(file_path: str) -> Tuple[str, str]:
        try:
            import subprocess
            import tempfile
            temp_dir = tempfile.gettempdir()
            temp_txt = os.path.join(temp_dir, f"{os.path.basename(file_path)}.txt")
            subprocess.run(
                ['antiword', file_path],
                stdout=open(temp_txt, 'w', encoding='utf-8'),
                stderr=subprocess.DEVNULL,
                timeout=30
            )
            with open(temp_txt, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            os.unlink(temp_txt)
            title = os.path.splitext(os.path.basename(file_path))[0]
            return title, content
        except Exception as e:
            title = os.path.splitext(os.path.basename(file_path))[0]
            return title, f"[无法解析.doc文件，请转换为.docx格式] {str(e)}"

    @staticmethod
    def _parse_pdf(file_path: str) -> Tuple[str, str]:
        text_parts = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text and text.strip():
                        text_parts.append(text.strip())
        except Exception as e:
            print(f"PDF解析警告: {e}")

        content = '\n'.join(text_parts)

        if not content.strip() or len(content.strip()) < 50:
            print("[INFO] 检测到扫描版PDF，尝试OCR识别...")
            ocr_content = FileParser._ocr_pdf(file_path)
            if ocr_content.strip():
                content = ocr_content
                print("[INFO] OCR识别成功")
            else:
                print("[WARNING] OCR识别失败，文件可能是图片型PDF且未安装OCR工具")

        title = os.path.splitext(os.path.basename(file_path))[0]
        if text_parts and text_parts[0]:
            first_line = text_parts[0].split('\n')[0].strip()
            if first_line and len(first_line) < 200:
                title = first_line
        elif content:
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line and len(line) < 200:
                    title = line
                    break

        return title, content

    @staticmethod
    def _ocr_pdf(file_path: str) -> str:
        if not FileParser.OCR_AVAILABLE and not FileParser._check_ocr_available():
            return ""

        try:
            import pytesseract
            from PIL import Image
            from pdf2image import convert_from_path

            images = convert_from_path(file_path, dpi=300)
            ocr_texts = []

            for i, image in enumerate(images):
                try:
                    text = pytesseract.image_to_string(image, lang=FileParser.OCR_LANG)
                    if text.strip():
                        ocr_texts.append(text.strip())
                except Exception as e:
                    print(f"第{i+1}页OCR识别失败: {e}")
                    continue

            return '\n'.join(ocr_texts)
        except ImportError as e:
            print(f"OCR依赖未安装: {e}")
            print("提示: 请安装 pytesseract、pdf2image 和 Pillow，并安装 Tesseract OCR 引擎")
            return ""
        except Exception as e:
            print(f"OCR识别失败: {e}")
            return ""

    @staticmethod
    def _parse_txt(file_path: str) -> Tuple[str, str]:
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'latin-1']
        content = ''
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
        if not content:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        title = os.path.splitext(os.path.basename(file_path))[0]
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line and len(line) < 200:
                title = line
                break
        return title, content

    @staticmethod
    def get_file_type(file_path: str) -> str:
        ext = Path(file_path).suffix.lower()
        type_map = {
            '.docx': 'Word文档',
            '.doc': 'Word文档',
            '.pdf': 'PDF文档',
            '.txt': '纯文本'
        }
        return type_map.get(ext, '未知类型')
