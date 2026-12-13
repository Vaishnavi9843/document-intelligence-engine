"""Run the Streamlit UI headlessly against a stand-in pipeline.

The real pipeline needs the PaddleOCR / PaddleX models, so these tests swap
in a fake `app.pipeline` that returns a stored result. They check that the
UI renders, shows the right numbers and reports errors instead of crashing.
"""

import json
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from PIL import Image  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

import streamlit as st  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "streamlit_app.py"
SAMPLE_JSON = ROOT / "data" / "output" / "sample-scanned-invoice.json"


def install_fake_pipeline(monkeypatch, tmp_path, fail=False, pages=1):
    seen_dpi = []

    class FakeLoader:
        dpi = 300

    class FakePipeline:
        def __init__(self, dpi=300, data_dir="data"):
            self.pdf_loader = FakeLoader()

        def process(self, pdf_path):
            seen_dpi.append(self.pdf_loader.dpi)
            if fail:
                raise RuntimeError("boom")
            result = json.loads(SAMPLE_JSON.read_text(encoding="utf-8"))
            first = result["pages"][0]
            image_path = tmp_path / "page.png"
            Image.new("RGB", (first["width"], first["height"]), "white").save(image_path)
            result["pages"] = []
            for number in range(1, pages + 1):
                page = json.loads(json.dumps(first))
                page["page_number"] = number
                page["image"] = image_path.as_posix()
                result["pages"].append(page)
            result["document"]["page_count"] = pages
            result["document"]["filename"] = Path(pdf_path).name
            return result

    module = types.ModuleType("app.pipeline")
    module.DocumentPipeline = FakePipeline
    monkeypatch.setitem(sys.modules, "app.pipeline", module)
    st.cache_resource.clear()
    return seen_dpi


@pytest.fixture(autouse=True)
def need_sample_json():
    if not SAMPLE_JSON.exists():
        pytest.skip("sample output JSON not present")


def expected_numbers():
    """Read the expected UI numbers from the stored sample, not from constants,
    so the tests keep passing if the sample JSON is regenerated."""
    page = json.loads(SAMPLE_JSON.read_text(encoding="utf-8"))["pages"][0]
    unassigned = sum(
        len(c["elements"]) for c in page["contexts"] if c["type"] == "unassigned"
    )
    return len(page["elements"]), len(page["layout"]), unassigned


def test_initial_screen_prompts_for_input():
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception
    assert any("Analyze document" in i.value for i in at.info)
    assert len(at.metric) == 0


def test_analyze_shows_metrics_and_tabs(monkeypatch, tmp_path):
    install_fake_pipeline(monkeypatch, tmp_path)
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.button(key="run").click().run()

    assert not at.exception
    assert not at.error
    metrics = {m.label: m.value for m in at.metric}
    words, regions, unassigned = expected_numbers()
    assert metrics["Document type"] == "scanned"
    assert metrics["Pages"] == "1"
    assert metrics["Words"] == str(words)
    assert metrics["Layout regions"] == str(regions)
    assert len(at.tabs) == 4
    # words outside every region trigger the explanatory note
    assert any("unassigned" in i.value for i in at.info) == (unassigned > 0)


def test_dpi_setting_reaches_the_pipeline(monkeypatch, tmp_path):
    seen_dpi = install_fake_pipeline(monkeypatch, tmp_path)
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.select_slider(key="dpi").set_value(150)
    at.button(key="run").click().run()
    assert not at.exception
    assert seen_dpi == [150]


def test_multipage_result_shows_page_selectors(monkeypatch, tmp_path):
    install_fake_pipeline(monkeypatch, tmp_path, pages=3)
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.button(key="run").click().run()

    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Pages"] == "3"
    assert metrics["Words"] == str(expected_numbers()[0] * 3)

    at.selectbox(key="layout_page").set_value(3).run()
    assert not at.exception
    at.selectbox(key="text_page").set_value(2).run()
    assert not at.exception


def test_pipeline_error_is_reported_not_raised(monkeypatch, tmp_path):
    install_fake_pipeline(monkeypatch, tmp_path, fail=True)
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.button(key="run").click().run()
    assert not at.exception
    assert any("Processing failed" in e.value for e in at.error)
    assert len(at.metric) == 0
