"""Tests for the summary/table helpers used by the UI."""

from app.reporting import (
    contexts_table,
    page_text,
    region_types,
    summarize_document,
)


def make_result():
    def ctx(region_id, type_, text, n_words, page=1, confidence=0.9):
        return {
            "region_id": region_id, "page": page, "type": type_,
            "confidence": confidence, "bbox": [0, 0, 1, 1], "text": text,
            "elements": [{"text": "w", "confidence": 1.0, "bbox": [0, 0, 1, 1]}] * n_words,
        }

    return {
        "document": {"filename": "doc.pdf", "document_type": "mixed", "page_count": 2},
        "pages": [
            {
                "page_number": 1, "processing_method": "ocr",
                "elements": [{"text": "a", "confidence": 0.8}, {"text": "b", "confidence": 1.0}],
                "layout": [{"type": "text"}, {"type": "table"}],
                "contexts": [
                    ctx("page1_region1", "text", "Hello world", 2),
                    ctx("page1_region2", "unassigned", "Leftover", 1, confidence=0.0),
                ],
            },
            {
                "page_number": 2, "processing_method": "native_pdf",
                "elements": [{"text": "c", "confidence": 1.0}],
                "layout": [{"type": "text"}],
                "contexts": [ctx("page2_region1", "text", "Page two", 1, page=2)],
            },
        ],
    }


def test_summarize_document_totals():
    summary = summarize_document(make_result())
    assert summary["words"] == 3
    assert summary["regions"] == 3
    assert summary["tables"] == 1
    assert summary["unassigned_words"] == 1
    assert summary["document_type"] == "mixed"
    assert abs(summary["mean_confidence"] - (0.8 + 1.0 + 1.0) / 3) < 1e-9


def test_summarize_document_per_page():
    pages = summarize_document(make_result())["pages"]
    assert [p["page"] for p in pages] == [1, 2]
    assert pages[0]["method"] == "ocr" and pages[1]["method"] == "native_pdf"
    assert pages[0]["region_types"] == {"text": 1, "table": 1}


def test_contexts_table_filters_by_page_and_type():
    result = make_result()
    assert len(contexts_table(result)) == 3
    assert [r["region"] for r in contexts_table(result, page_number=2)] == ["page2_region1"]
    only_text = contexts_table(result, types=["text"])
    assert {r["type"] for r in only_text} == {"text"}


def test_page_text_joins_regions_in_order():
    assert page_text(make_result(), 1) == "Hello world\n\nLeftover"
    assert page_text(make_result(), 99) == ""


def test_region_types_sorted_and_unique():
    assert region_types(make_result()) == ["text", "unassigned"]


def test_empty_page_has_no_confidence():
    result = {
        "document": {"filename": "e.pdf", "document_type": "scanned", "page_count": 1},
        "pages": [{"page_number": 1, "processing_method": "ocr",
                   "elements": [], "layout": [], "contexts": []}],
    }
    assert summarize_document(result)["mean_confidence"] is None
