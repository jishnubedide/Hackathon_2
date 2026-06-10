import io
import os
from typing import Optional
import pypdf

# Try to import OCR libraries optionally
try:
    from PIL import Image
    import pytesseract
    HAS_OCR = True
except ImportError:
    Image = None  # type: ignore
    pytesseract = None  # type: ignore
    HAS_OCR = False

class ParserService:
    @staticmethod
    def parse_file(file_bytes: bytes, filename: str) -> str:
        """
        Parses textbook content based on the file type.
        Supports: .txt, .pdf, and images (.png, .jpg, .jpeg) via OCR if libraries are present.
        """
        ext = os.path.splitext(filename.lower())[1]

        if ext == ".txt":
            return ParserService._parse_txt(file_bytes)
        elif ext == ".pdf":
            return ParserService._parse_pdf(file_bytes)
        elif ext in [".png", ".jpg", ".jpeg"]:
            return ParserService._parse_image_ocr(file_bytes)
        else:
            raise ValueError(f"Unsupported file format: {ext}. Please upload a .txt, .pdf, or image file.")

    @staticmethod
    def _parse_txt(file_bytes: bytes) -> str:
        """
        Decodes raw bytes into a plain text string.
        """
        try:
            return file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            # Fallback to general encoding
            return file_bytes.decode("latin-1")

    @staticmethod
    def _parse_pdf(file_bytes: bytes) -> str:
        """
        Extracts plain text from a PDF document using pypdf.
        """
        pdf_file = io.BytesIO(file_bytes)
        reader = pypdf.PdfReader(pdf_file)
        text_content = []

        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_content.append(page_text)

        extracted_text = "\n".join(text_content).strip()
        if not extracted_text:
            raise ValueError(
                "PDF contains no extractable text. It might be scanned. "
                "Try copy-pasting the text directly into the input area or upload an image."
            )
        return extracted_text

    @staticmethod
    def _parse_image_ocr(file_bytes: bytes) -> str:
        """
        Performs optical character recognition (OCR) on an image using pytesseract.
        """
        if not HAS_OCR or Image is None or pytesseract is None:
            raise ImportError(
                "Image OCR libraries are not installed. "
                "Please make sure 'pillow' and 'pytesseract' are installed, and Tesseract-OCR is present on your system."
            )

        try:
            img = Image.open(io.BytesIO(file_bytes))
            # Perform OCR (tries English and Telugu if trained data exists, otherwise defaults)
            # Standard lang is English ('eng'). If Telugu data is present, can specify 'eng+tel'
            # Let's check for standard english or default OCR
            ocr_text = pytesseract.image_to_string(img)
            cleaned_text = ocr_text.strip()
            if not cleaned_text:
                raise ValueError("OCR generated an empty string. The image might be blurry or contain unreadable fonts.")
            return cleaned_text
        except Exception as e:
            raise RuntimeError(f"OCR Processing failed: {str(e)}. Please try copy-pasting text directly.")
