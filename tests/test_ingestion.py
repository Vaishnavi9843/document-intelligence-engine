"""Tests for PDF loading and digital/scanned detection (needs PyMuPDF)."""

from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")

from app.detection.document_detector import DocumentDetector  # noqa: E402
from app.ingestion.pdf_loader import PDFLoader  # noqa: E402

INPUT = Path(__file__).resolve().parent.parent / "data" / "input"


def test_digital_pdf_is_detected_as_digital():
    result = DocumentDetector().detect(str(INPUT / "sample.pdf"))
    assert result["document_type"] == "digital"
    assert result["text_pages"] == result["total_pages"]


def test_scanned_pdf_is_detected_as_scanned():
    result = DocumentDetector().detect(str(INPUT / "sample-scanned-invoice.pdf"))
    assert result["document_type"] == "scanned"
    assert result["text_pages"] == 0


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        DocumentDetector().detect("does_not_exist.pdf")


def test_render_pages_creates_one_png_per_page(tmp_path):
    loader = PDFLoader(dpi=72)
    pages = loader.render_pages(str(INPUT / "sample.pdf"), str(tmp_path))
    assert len(pages) == loader.get_page_count(str(INPUT / "sample.pdf"))
    assert Path(pages[0]["image_path"]).exists()


def test_native_elements_have_scaled_boxes(tmp_path):
    loader = PDFLoader(dpi=72)
    pdf = str(INPUT / "sample.pdf")
    pages = loader.render_pages(pdf, str(tmp_path))
    elements = loader.extract_native_elements(pdf, pages)[0]["elements"]
    assert elements
    x0, y0, x1, y1 = elements[0]["bbox"]
    assert x1 > x0 and y1 > y0
    assert elements[0]["source"] == "native_pdf"
