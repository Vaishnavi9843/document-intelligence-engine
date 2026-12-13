"""Helpers that turn a pipeline result into summaries and table rows.

These functions are pure Python (no Streamlit, no OCR models), so they are
easy to unit-test and reuse from scripts or a UI.
"""

from collections import Counter


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def summarize_page(page: dict) -> dict:
    """Key numbers for one page of a pipeline result."""
    elements = page.get("elements", [])
    contexts = page.get("contexts", [])

    unassigned_words = sum(
        len(context.get("elements", []))
        for context in contexts
        if context["type"] == "unassigned"
    )

    layout_regions = page.get("layout", [])

    return {
        "page": page["page_number"],
        "method": page.get("processing_method"),
        "words": len(elements),
        "regions": len(layout_regions),
        "tables": sum(1 for r in layout_regions if r["type"] == "table"),
        "unassigned_words": unassigned_words,
        "mean_confidence": _mean([e["confidence"] for e in elements]),
        "region_types": dict(Counter(r["type"] for r in layout_regions)),
    }


def summarize_document(result: dict) -> dict:
    """Document-level totals plus one summary row per page."""
    pages = [summarize_page(page) for page in result["pages"]]

    all_confidences = [
        element["confidence"]
        for page in result["pages"]
        for element in page.get("elements", [])
    ]

    return {
        "filename": result["document"]["filename"],
        "document_type": result["document"]["document_type"],
        "page_count": result["document"]["page_count"],
        "words": sum(p["words"] for p in pages),
        "regions": sum(p["regions"] for p in pages),
        "tables": sum(p["tables"] for p in pages),
        "unassigned_words": sum(p["unassigned_words"] for p in pages),
        "mean_confidence": _mean(all_confidences),
        "pages": pages,
    }


def contexts_table(
    result: dict,
    page_number: int | None = None,
    types: list[str] | None = None,
) -> list[dict]:
    """Flat rows (one per structured region), optionally filtered."""
    rows = []

    for page in result["pages"]:
        if page_number is not None and page["page_number"] != page_number:
            continue

        for context in page.get("contexts", []):
            if types and context["type"] not in types:
                continue

            rows.append({
                "region": context["region_id"],
                "type": context["type"],
                "confidence": round(context["confidence"], 3),
                "words": len(context.get("elements", [])),
                "text": context["text"],
            })

    return rows


def page_text(result: dict, page_number: int) -> str:
    """The page's text in reading order, one region per paragraph."""
    for page in result["pages"]:
        if page["page_number"] == page_number:
            return "\n\n".join(
                context["text"]
                for context in page.get("contexts", [])
                if context["text"].strip()
            )
    return ""


def region_types(result: dict) -> list[str]:
    """Distinct region types present in the result, sorted."""
    return sorted({
        context["type"]
        for page in result["pages"]
        for context in page.get("contexts", [])
    })
