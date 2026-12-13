"""Unit tests for the pure-Python context stage (no OCR models needed)."""

from app.context.context_builder import ContextBuilder
from app.context.reading_order import ReadingOrder
from app.context.region_grouper import RegionGrouper


def word(text, bbox, page=1, confidence=0.99):
    return {"page": page, "text": text, "confidence": confidence, "bbox": bbox}


def region(type_, bbox, page=1, confidence=0.9):
    return {"page": page, "type": type_, "confidence": confidence, "bbox": bbox}


# ---------------------------------------------------------------- grouping

def test_word_inside_region_is_assigned():
    grouped = RegionGrouper().group(
        [word("Hello", [10, 10, 50, 30])],
        [region("text", [0, 0, 100, 100])],
    )
    assert [e["text"] for e in grouped[0]["ocr_elements"]] == ["Hello"]


def test_word_outside_every_region_is_kept_as_unassigned():
    grouped = RegionGrouper().group(
        [word("Inside", [10, 10, 50, 30]), word("Lost", [500, 500, 560, 520])],
        [region("text", [0, 0, 100, 100])],
    )
    assert grouped[-1]["type"] == "unassigned"
    assert [e["text"] for e in grouped[-1]["ocr_elements"]] == ["Lost"]
    assert grouped[-1]["bbox"] == [500, 500, 560, 520]
    assert grouped[-1]["page"] == 1


def test_no_unassigned_region_when_everything_matches():
    grouped = RegionGrouper().group(
        [word("A", [10, 10, 20, 20])], [region("text", [0, 0, 100, 100])]
    )
    assert all(r["type"] != "unassigned" for r in grouped)


def test_overlap_below_threshold_is_not_assigned():
    # only 10% of the word lies inside the region
    grouped = RegionGrouper().group(
        [word("Edge", [90, 0, 190, 10])], [region("text", [0, 0, 100, 100])]
    )
    assert grouped[0]["ocr_elements"] == []
    assert grouped[-1]["type"] == "unassigned"


def test_zero_area_word_does_not_crash():
    grouped = RegionGrouper().group(
        [word("dot", [5, 5, 5, 5])], [region("text", [0, 0, 100, 100])]
    )
    assert grouped[0]["ocr_elements"] == []


def test_no_words_returns_empty_regions_only():
    grouped = RegionGrouper().group([], [region("text", [0, 0, 10, 10])])
    assert len(grouped) == 1 and grouped[0]["ocr_elements"] == []


# ----------------------------------------------------------- reading order

def test_regions_sorted_top_to_bottom_then_left_to_right():
    regions = [
        region("b", [200, 100, 300, 150]),
        region("c", [0, 300, 100, 350]),
        region("a", [0, 100, 100, 150]),
    ]
    order = [r["type"] for r in ReadingOrder().sort_regions(regions)]
    assert order == ["a", "b", "c"]


def test_unassigned_region_is_always_last():
    regions = [
        {**region("unassigned", [0, 0, 5, 5]), "ocr_elements": []},
        region("text", [0, 500, 100, 600]),
    ]
    order = [r["type"] for r in ReadingOrder().sort_regions(regions)]
    assert order == ["text", "unassigned"]


# ---------------------------------------------------------- context builder

def test_context_builder_joins_words_in_reading_order():
    grouped = RegionGrouper().group(
        [word("world", [60, 10, 100, 30]), word("Hello", [10, 10, 50, 30])],
        [region("text", [0, 0, 120, 50])],
    )
    contexts = ContextBuilder().build(grouped)
    assert contexts[0]["text"] == "Hello world"
    assert contexts[0]["region_id"] == "page1_region1"
    assert contexts[0]["type"] == "text"


def test_end_to_end_no_word_is_lost():
    words = [word(f"w{i}", [i * 30, 10, i * 30 + 25, 30]) for i in range(10)]
    contexts = ContextBuilder().build(
        RegionGrouper().group(words, [region("text", [0, 0, 100, 50])])
    )
    assert sum(len(c["elements"]) for c in contexts) == len(words)
