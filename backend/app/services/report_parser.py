"""
backend/app/services/report_parser.py
-------------------------------------
Medical report upload validation, PDF text extraction (PyMuPDF),
image OCR (Tesseract via Pillow/pytesseract with graceful fallback),
and structured laboratory value extraction.

Strict Safety Rules:
- Never invent missing test values.
- Never assume a universal reference range.
- Use the reference range printed on the patient's report whenever available.
- If the range is unavailable, label the value as "Requires Interpretation".
- Explain that abnormal results do not independently establish a disease.
"""

import io
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf
from PIL import Image

from backend.app.core.config import MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
}

COMMON_LAB_TESTS: Dict[str, str] = {
    "hemoglobin": "Hemoglobin (Hb)",
    "hb": "Hemoglobin (Hb)",
    "hgb": "Hemoglobin (Hb)",
    "wbc": "White Blood Cell Count (WBC)",
    "total leukocyte count": "White Blood Cell Count (WBC)",
    "tlc": "White Blood Cell Count (WBC)",
    "rbc": "Red Blood Cell Count (RBC)",
    "platelet": "Platelet Count",
    "platelets": "Platelet Count",
    "hematocrit": "Hematocrit (PCV)",
    "pcv": "Hematocrit (PCV)",
    "mcv": "Mean Corpuscular Volume (MCV)",
    "fasting blood glucose": "Fasting Blood Glucose",
    "fasting glucose": "Fasting Blood Glucose",
    "blood glucose": "Blood Glucose",
    "fbs": "Fasting Blood Glucose",
    "rbs": "Random Blood Glucose",
    "hba1c": "HbA1c",
    "total cholesterol": "Total Cholesterol",
    "cholesterol": "Total Cholesterol",
    "hdl": "HDL Cholesterol",
    "ldl": "LDL Cholesterol",
    "triglycerides": "Triglycerides",
    "tsh": "Thyroid Stimulating Hormone (TSH)",
    "t3": "Triiodothyronine (T3)",
    "t4": "Thyroxine (T4)",
    "creatinine": "Serum Creatinine",
    "urea": "Blood Urea",
    "bilirubin": "Total Bilirubin",
    "sgpt": "ALT (SGPT)",
    "alt": "ALT (SGPT)",
    "sgot": "AST (SGOT)",
    "ast": "AST (SGOT)",
}


def validate_and_save_upload(
    original_filename: str,
    content_type: Optional[str],
    file_bytes: bytes,
) -> Tuple[str, str, int]:
    """
    Validate file extension, MIME type, and size, then store with a randomized UUID filename.
    Returns: (stored_filename, extension, file_size_bytes)
    """
    safe_name = Path(original_filename or "report").name
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file format. Please upload PDF, JPG, JPEG, or PNG files only.")

    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Unsupported MIME type: {content_type}.")

    size = len(file_bytes)
    if size == 0:
        raise ValueError("Uploaded file is empty.")
    if size > MAX_UPLOAD_SIZE_BYTES:
        raise ValueError("File exceeds the maximum allowed size of 10 MB.")

    stored_filename = f"{uuid.uuid4().hex}{ext}"
    destination = (UPLOAD_DIR / stored_filename).resolve()
    if destination.parent != UPLOAD_DIR.resolve():
        raise ValueError("Invalid storage path detected.")

    destination.write_bytes(file_bytes)
    return stored_filename, ext, size


def delete_stored_file(stored_filename: str) -> None:
    """Safely delete a stored report file from disk without path traversal."""
    candidate = (UPLOAD_DIR / Path(stored_filename).name).resolve()
    if candidate.parent == UPLOAD_DIR.resolve() and candidate.exists():
        candidate.unlink()


def _try_ocr_image(image: Image.Image) -> Tuple[str, Optional[str]]:
    """Run Tesseract OCR on a PIL Image, returning (text, warning_note)."""
    try:
        import pytesseract
        text = pytesseract.image_to_string(image)
        return text or "", None
    except Exception as exc:
        return "", (
            "OCR engine (Tesseract) is not available on this server environment. "
            "You can manually enter or review laboratory values below. "
            f"(Detail: {type(exc).__name__})"
        )


def extract_text_from_report(file_path: Path, ext: str) -> Tuple[str, str, Optional[str]]:
    """
    Extract text from PDF (PyMuPDF) or Image (Tesseract OCR).
    Returns: (extracted_text, extraction_method, warning_note)
    """
    if ext == ".pdf":
        doc = pymupdf.open(str(file_path))
        pages_text = [page.get_text("text") for page in doc]
        combined_text = "\n".join(pages_text).strip()
        if combined_text:
            return combined_text, "PyMuPDF (PDF Text Extraction)", None

        # Scanned PDF without embedded text: render first 2 pages for OCR
        ocr_chunks: List[str] = []
        warning: Optional[str] = None
        for page in doc[:2]:
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            txt, warn = _try_ocr_image(img)
            if txt:
                ocr_chunks.append(txt)
            if warn and not warning:
                warning = warn
        return "\n".join(ocr_chunks).strip(), "PyMuPDF + Tesseract OCR (Scanned PDF)", warning

    # Image report (.jpg, .jpeg, .png)
    img = Image.open(file_path)
    txt, warn = _try_ocr_image(img)
    return txt.strip(), "Pillow + Tesseract OCR (Image)", warn


def _evaluate_against_printed_range(
    numeric_val: Optional[float],
    ref_range: Optional[str],
    flag_hint: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Compare a numeric value ONLY against the laboratory reference range printed on the report.
    Never assumes a universal reference range.
    """
    if flag_hint:
        hint = flag_hint.strip().upper()
        if hint in {"H", "HIGH"}:
            return (
                "Above Printed Range",
                "Marked high relative to the report's printed reference range. An isolated abnormal value does not independently establish a disease; please review with a qualified doctor.",
            )
        if hint in {"L", "LOW"}:
            return (
                "Below Printed Range",
                "Marked low relative to the report's printed reference range. An isolated abnormal value does not independently establish a disease; please review with a qualified doctor.",
            )

    if numeric_val is None or not ref_range:
        return (
            "Requires Interpretation",
            "No reference range was detected on this line of the report. Please compare with your printed lab sheet and consult a clinician.",
        )

    range_match = re.search(r"(\d+(?:\.\d+)?)\s*[-–to]+\s*(\d+(?:\.\d+)?)", ref_range)
    if not range_match:
        return (
            "Requires Interpretation",
            "Printed reference range format could not be parsed automatically; please review with your doctor.",
        )

    low_bound = float(range_match.group(1))
    high_bound = float(range_match.group(2))

    if numeric_val < low_bound:
        return (
            "Below Printed Range",
            f"Value ({numeric_val}) is below the printed reference range ({low_bound}–{high_bound}). Abnormal lab results alone do not establish a diagnosis; discuss with a healthcare professional.",
        )
    if numeric_val > high_bound:
        return (
            "Above Printed Range",
            f"Value ({numeric_val}) is above the printed reference range ({low_bound}–{high_bound}). Abnormal lab results alone do not establish a diagnosis; discuss with a healthcare professional.",
        )
    return (
        "Within Printed Range",
        f"Value ({numeric_val}) falls within the printed reference range ({low_bound}–{high_bound}).",
    )


def parse_lab_values_from_text(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parse laboratory test names, measured values, units, and printed reference ranges.
    Never fabricates missing values.
    """
    if not raw_text:
        return []

    extracted: List[Dict[str, Any]] = []
    seen_tests = set()

    # Pattern matches lines like:
    # Hemoglobin: 13.5 g/dL (12.0 - 16.0)
    # Fasting Blood Glucose   118 mg/dL   70-99   H
    line_pattern = re.compile(
        r"^(?P<name>[A-Za-z0-9\s\(\)/\-]{2,48}?)[:\s]+(?P<val>\d+(?:,\d{3})*(?:\.\d+)?)\s*(?P<unit>[A-Za-z/%µ\^\d\*]+)?(?:\s*[\(\[]?\s*(?P<range>\d+(?:\.\d+)?\s*[-–to]+\s*\d+(?:\.\d+)?)\s*[\)\]]?)?(?:\s+(?P<flag>H|L|HIGH|LOW|NORMAL))?",
        re.IGNORECASE,
    )

    for raw_line in raw_text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if len(line) < 5:
            continue

        match = line_pattern.match(line)
        if not match:
            continue

        raw_name = match.group("name").strip(" :-")
        lower_name = raw_name.lower()

        canonical_name: Optional[str] = None
        for key, display in COMMON_LAB_TESTS.items():
            if key in lower_name:
                canonical_name = display
                break

        if not canonical_name:
            # Keep other clearly formatted lab lines only if a unit or range was found
            if not match.group("unit") and not match.group("range"):
                continue
            canonical_name = raw_name.title()

        if canonical_name in seen_tests:
            continue
        seen_tests.add(canonical_name)

        val_str = match.group("val").replace(",", "")
        try:
            numeric_val = float(val_str)
        except ValueError:
            numeric_val = None

        unit = (match.group("unit") or "").strip()
        ref_range = (match.group("range") or "").strip()
        flag_hint = match.group("flag")

        status_indicator, explanation = _evaluate_against_printed_range(
            numeric_val, ref_range, flag_hint
        )

        extracted.append(
            {
                "test_name": canonical_name,
                "measured_value": val_str,
                "numeric_value": numeric_val,
                "unit": unit,
                "reference_range": ref_range,
                "status_indicator": status_indicator,
                "explanation": explanation,
            }
        )

    return extracted


def build_report_summary(
    lab_values: List[Dict[str, Any]],
    extraction_method: str,
    warning_note: Optional[str] = None,
) -> str:
    """Create a clear, non-diagnostic summary of extracted laboratory values."""
    if not lab_values:
        base = (
            f"Report processed using {extraction_method}. No structured laboratory test values "
            "were automatically matched. You can manually add or edit values for your records."
        )
        return f"{base} {warning_note}" if warning_note else base

    abnormal_count = sum(
        1 for item in lab_values if item["status_indicator"] in {"Above Printed Range", "Below Printed Range"}
    )
    unranged_count = sum(
        1 for item in lab_values if item["status_indicator"] == "Requires Interpretation"
    )
    summary = (
        f"Extracted {len(lab_values)} laboratory value(s) via {extraction_method}. "
        f"{abnormal_count} value(s) were outside the printed reference range and "
        f"{unranged_count} value(s) require clinician interpretation. "
        "Abnormal lab values alone do not confirm a diagnosis—please review this report with your doctor."
    )
    return f"{summary} {warning_note}" if warning_note else summary
