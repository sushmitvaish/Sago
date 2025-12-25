"""PDF extraction module for pitch decks."""
import PyPDF2
from typing import Dict, List
from pathlib import Path
from .logger_config import setup_logger

logger = setup_logger(__name__)

# Optional OCR support for image-based PDFs
try:
    from pdf2image import convert_from_path
    import pytesseract
    OCR_AVAILABLE = True
    logger.info("OCR dependencies (pdf2image, pytesseract) available")
except ImportError:
    OCR_AVAILABLE = False
    logger.warning("OCR dependencies not available - image-based PDFs may not extract properly")


class PitchDeckExtractor:
    """Extract and structure content from pitch deck PDFs."""

    def __init__(self, pdf_path: str, use_ocr: bool = True):
        self.pdf_path = Path(pdf_path)
        self.text_content = ""
        self.structured_data = {}
        self.use_ocr = use_ocr and OCR_AVAILABLE

        logger.info(f"Initializing PitchDeckExtractor for: {self.pdf_path.name}")
        logger.debug(f"Full path: {self.pdf_path}")
        logger.debug(f"OCR enabled: {self.use_ocr}")

    def extract_text(self) -> str:
        """Extract all text from PDF. Falls back to OCR if text extraction yields little content."""
        logger.info(f"Starting text extraction from: {self.pdf_path.name}")

        # Try standard text extraction first
        with open(self.pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)
            logger.info(f"PDF has {num_pages} pages")
            text_parts = []

            for page_num, page in enumerate(pdf_reader.pages, 1):
                page_text = page.extract_text()
                text_parts.append(f"--- Page {page_num} ---\n{page_text}\n")
                logger.debug(f"Extracted {len(page_text)} chars from page {page_num}")

            self.text_content = "\n".join(text_parts)
            logger.info(f"Standard extraction complete: {len(self.text_content)} total chars")

        # Check if we got meaningful text (more than just page markers and numbers)
        actual_text = self.text_content.replace("--- Page", "").replace("---", "").strip()

        # Count actual words (not just numbers/whitespace)
        import re
        words = re.findall(r'[a-zA-Z]{3,}', actual_text)  # Words with 3+ letters
        word_count = len(words)

        # Check text quality: ratio of common English words vs garbled text
        # Common words that should appear in most business docs
        common_words = re.findall(
            r'\b(the|and|for|are|but|not|you|all|can|her|was|one|our|out|day|get|has|him|his|how|man|new|now|old|see|two|way|who|boy|did|its|let|put|say|she|too|use|market|company|business|product|service|customer|user|revenue|growth|team|investor|million|billion|year|years|problem|solution|value|data|platform|technology|system|process|time|people|work|make|need|want|have|from|that|with|this|will|your|they|been|have|their|would|there|could|other|than|then|them|these|some|into|more|must|such|very|when|many|most|only|over|such|take|than|them|well|even|good|great|high|large|long|much|about|after|again|before|between|different|every|first|through|under|where|while|still)\b',
            actual_text.lower()
        )
        common_word_ratio = len(common_words) / max(word_count, 1)

        # Trigger OCR if: too few words OR text appears garbled (low common word ratio)
        if (word_count < 20 or common_word_ratio < 0.15) and self.use_ocr:
            if word_count < 20:
                print(f"  ⚠️  Little meaningful text extracted ({word_count} words). Attempting OCR (this may take a minute)...")
            else:
                print(f"  ⚠️  Text appears garbled ({common_word_ratio:.1%} recognizable words). Attempting OCR (this may take a minute)...")
            self.text_content = self._extract_with_ocr()

        return self.text_content

    def _extract_with_ocr(self) -> str:
        """Extract text using OCR for image-based PDFs."""
        if not OCR_AVAILABLE:
            print("  ❌ OCR libraries not installed. Install with: pip install pdf2image pytesseract")
            return self.text_content

        try:
            # Convert PDF pages to images
            images = convert_from_path(str(self.pdf_path), dpi=200)

            text_parts = []
            for page_num, image in enumerate(images, 1):
                print(f"    OCR processing page {page_num}/{len(images)}...")
                # Extract text from image using Tesseract
                page_text = pytesseract.image_to_string(image)
                text_parts.append(f"--- Page {page_num} (OCR) ---\n{page_text}\n")

            ocr_text = "\n".join(text_parts)
            print("  ✅ OCR completed")
            return ocr_text

        except Exception as e:
            print(f"  ❌ OCR failed: {e}")
            print("  💡 Make sure Tesseract is installed: brew install tesseract")
            return self.text_content

    def get_metadata(self) -> Dict:
        """Extract PDF metadata."""
        with open(self.pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            metadata = {
                'num_pages': len(pdf_reader.pages),
                'file_name': self.pdf_path.name,
                'file_size': self.pdf_path.stat().st_size
            }
        return metadata
