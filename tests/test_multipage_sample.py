"""The bundled multi-page invoice should be a 3-page digital PDF."""

from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")

from app.detection.document_detector import DocumentDetector  # noqa: E402

PDF = Path(__file__).resolve().parent.parent / "data" / "input" / "sample-multipage-invoice.pdf"


def test_multipage_invoice_is_digital_with_three_pages():
    result = DocumentDetector().detect(str(PDF))
    assert result["document_type"] == "digital"
    assert result["total_pages"] == 3


def test_table_header_repeats_and_totals_are_on_last_page():
    with pymupdf.open(PDF) as document:
        texts = [page.get_text() for page in document]
    assert all("Description" in text for text in texts)
    assert "Total due" in texts[-1]
    assert "Total due" not in texts[0]
