import pytesseract
from pdf2image import convert_from_path
from PIL import Image
import cv2
import numpy as np
from PyPDF2 import PdfReader


def preprocess_image(pil_img):
    """Enhance image for better OCR accuracy (grayscale, binarize, deskew)."""
    img = np.array(pil_img.convert("L"))
    # Thresholding
    _, thresh = cv2.threshold(img, 150, 255, cv2.THRESH_BINARY)

    # Deskew using image moments
    coords = np.column_stack(np.where(thresh > 0))
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    (h, w) = thresh.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    deskewed = cv2.warpAffine(
        thresh, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    return Image.fromarray(deskewed)


def parse_pdf(path, ocr_fallback=True, languages="eng"):
    """Extract text from PDF with smarter OCR fallback per-page."""
    text = ""

    # --- First try PyPDF2 ---
    try:
        with open(path, "rb") as f:
            reader = PdfReader(f)
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text += page_text + "\n"
    except Exception as e:
        print(f"[WARN] PyPDF2 failed: {e}")

    # --- If OCR fallback is enabled ---
    if ocr_fallback:
        try:
            images = convert_from_path(path, dpi=300)
            for i, img in enumerate(images):
                # Run OCR only if no text found OR page looked empty
                if not text.strip():
                    processed = preprocess_image(img)
                    page_text = pytesseract.image_to_string(processed, lang=languages)
                    text += page_text + "\n"
        except Exception as e:
            print(f"[ERROR] OCR fallback failed: {e}")
            return text.strip()

    return text.strip()