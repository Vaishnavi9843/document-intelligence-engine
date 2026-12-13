"""Streamlit demo for the Document Intelligence Engine.

Run it from the project root:

    streamlit run streamlit_app.py

Pick a sample PDF (or upload your own), click "Analyze document", then
explore the detected layout, the structured text and the raw JSON.
"""

import json
import re
import tempfile
import time
import traceback
from pathlib import Path

import streamlit as st

from app.reporting import (
    contexts_table,
    page_text,
    region_types,
    summarize_document,
)
from visualize import COLORS, DEFAULT_COLOR, draw_overlay

ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = ROOT / "data" / "input"

# Everything the UI generates (page images, JSON, uploads) lives in the OS
# temp folder, so running the demo never touches files tracked in git.
WORK_DIR = Path(tempfile.gettempdir()) / "document_intelligence_ui"

st.set_page_config(
    page_title="Document Intelligence Engine",
    page_icon="📄",
    layout="wide",
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

@st.cache_resource(
    show_spinner="Loading OCR and layout models "
    "(the first run downloads them, so it can take a few minutes)…"
)
def get_pipeline():
    """Create the pipeline once; model loading is the slow part."""
    from app.pipeline import DocumentPipeline

    return DocumentPipeline(data_dir=str(WORK_DIR))


def list_samples() -> list[Path]:
    return sorted(SAMPLES_DIR.glob("*.pdf"))


def save_upload(uploaded) -> Path:
    uploads = WORK_DIR / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(uploaded.name).name)
    path = uploads / safe_name
    path.write_bytes(uploaded.getbuffer())
    return path


def load_page_image(page: dict):
    """Open the rendered page image referenced in the result, if present."""
    from PIL import Image

    path = Path(str(page.get("image", "")).replace("\\", "/"))
    if not path.exists():
        path = ROOT / path
    if not path.exists():
        return None
    return Image.open(path)


def png_bytes(image) -> bytes:
    import io

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def legend_markdown(region_counts: dict) -> str:
    lines = []
    for region_type, count in sorted(region_counts.items()):
        color = COLORS.get(region_type, DEFAULT_COLOR)
        lines.append(
            f"<span style='color:{color};font-size:1.2em'>■</span> "
            f"{region_type} ({count})"
        )
    return "<br>".join(lines)


# ---------------------------------------------------------------------------
# sidebar: input + settings
# ---------------------------------------------------------------------------

st.sidebar.title("📄 Document Intelligence")
st.sidebar.caption(
    "Turns PDFs, digital or scanned, into layout-aware structured JSON."
)

source = st.sidebar.radio(
    "Input", ["Sample document", "Upload a PDF"], key="source"
)

pdf_path = None

if source == "Sample document":
    samples = list_samples()
    if samples:
        choice = st.sidebar.selectbox(
            "Sample", samples, format_func=lambda p: p.name, key="sample"
        )
        pdf_path = choice
    else:
        st.sidebar.warning(f"No PDFs found in {SAMPLES_DIR}")
else:
    uploaded = st.sidebar.file_uploader("PDF file", type=["pdf"], key="upload")
    if uploaded is not None:
        pdf_path = save_upload(uploaded)

dpi = st.sidebar.select_slider(
    "Render resolution (DPI)",
    options=[150, 200, 300],
    value=200,
    help="Higher DPI can read small text better but is slower. "
    "300 matches the command-line default.",
    key="dpi",
)

run_clicked = st.sidebar.button(
    "Analyze document",
    type="primary",
    disabled=pdf_path is None,
    key="run",
)

st.sidebar.divider()
st.sidebar.markdown(
    "**How it works**\n\n"
    "1. Detect digital / scanned / mixed\n"
    "2. Native text *or* OpenCV + PaddleOCR\n"
    "3. Layout model finds titles, text, tables…\n"
    "4. Words are grouped into regions in reading order"
)

# ---------------------------------------------------------------------------
# run the pipeline
# ---------------------------------------------------------------------------

if run_clicked and pdf_path is not None:
    try:
        started = time.perf_counter()
        pipeline = get_pipeline()
        pipeline.pdf_loader.dpi = dpi
        with st.spinner(f"Analyzing {pdf_path.name}…"):
            result = pipeline.process(str(pdf_path))
        st.session_state["result"] = result
        st.session_state["seconds"] = time.perf_counter() - started
        st.session_state["dpi_used"] = dpi
    except Exception as exc:  # shown to the user instead of a blank page
        st.session_state.pop("result", None)
        st.error(f"Processing failed: {exc}")
        with st.expander("Technical details"):
            st.code(traceback.format_exc())

# ---------------------------------------------------------------------------
# main area
# ---------------------------------------------------------------------------

st.title("Document Intelligence Engine")

result = st.session_state.get("result")

if result is None:
    st.info(
        "Choose a sample or upload a PDF in the sidebar, then click "
        "**Analyze document**."
    )
    st.markdown(
        "**Good things to try**\n\n"
        "- `sample.pdf`: a *digital* PDF, so the native text layer is used.\n"
        "- `sample-scanned-invoice.pdf`: a *scanned* PDF, so OCR runs.\n"
        "- `sample-multipage-invoice.pdf`: a 3-page invoice whose table "
        "continues across pages."
    )
    st.stop()

summary = summarize_document(result)

st.subheader(summary["filename"])
st.caption(
    f"Processed in {st.session_state.get('seconds', 0):.1f} s "
    f"at {st.session_state.get('dpi_used', '?')} DPI"
)

metric_cols = st.columns(5)
metric_cols[0].metric("Document type", summary["document_type"])
metric_cols[1].metric("Pages", summary["page_count"])
metric_cols[2].metric("Words", summary["words"])
metric_cols[3].metric("Layout regions", summary["regions"])
confidence = summary["mean_confidence"]
metric_cols[4].metric(
    "Mean text confidence",
    f"{confidence:.1%}" if confidence is not None else "n/a",
    help="OCR confidence for scanned pages. Native PDF text is always 100%.",
)

if summary["unassigned_words"]:
    st.info(
        f"{summary['unassigned_words']} word(s) were not inside any detected "
        "layout region. They are kept in an **unassigned** region, so no "
        "text is lost."
    )

tab_overview, tab_layout, tab_text, tab_json = st.tabs(
    ["Overview", "Layout", "Structured text", "JSON"]
)

pages = result["pages"]
page_numbers = [page["page_number"] for page in pages]

# ------------------------------------------------------------------ overview
with tab_overview:
    st.markdown("**Per-page summary**")
    st.dataframe(
        [
            {
                "page": p["page"],
                "method": p["method"],
                "words": p["words"],
                "regions": p["regions"],
                "tables": p["tables"],
                "unassigned words": p["unassigned_words"],
                "region types": ", ".join(
                    f"{name} × {count}"
                    for name, count in sorted(p["region_types"].items())
                ),
            }
            for p in summary["pages"]
        ],
        hide_index=True,
    )
    st.caption(
        "*method* is `native_pdf` when the page has an embedded text layer "
        "and `ocr` when it had to be read from the image."
    )

# -------------------------------------------------------------------- layout
with tab_layout:
    if len(page_numbers) > 1:
        layout_page_no = st.selectbox("Page", page_numbers, key="layout_page")
    else:
        layout_page_no = page_numbers[0]

    show_words = st.checkbox("Show word boxes", value=False, key="show_words")
    page = next(p for p in pages if p["page_number"] == layout_page_no)
    image = load_page_image(page)

    if image is None:
        st.warning(
            "The rendered page image was not found, so the overlay can't be "
            "drawn. Run the analysis again."
        )
    else:
        overlay = draw_overlay(image, page, show_words)
        full_size_png = png_bytes(overlay)

        preview = overlay.copy()
        preview.thumbnail((1100, 1600))

        image_col, info_col = st.columns([3, 2])
        with image_col:
            st.image(preview, caption=f"Page {layout_page_no}")
        with info_col:
            region_counts = {}
            for region in page.get("layout", []):
                region_counts[region["type"]] = (
                    region_counts.get(region["type"], 0) + 1
                )
            st.markdown("**Detected regions**")
            if region_counts:
                st.markdown(
                    legend_markdown(region_counts), unsafe_allow_html=True
                )
            else:
                st.write("No layout regions detected on this page.")
            st.download_button(
                "Download full-size overlay (PNG)",
                data=full_size_png,
                file_name=f"{Path(summary['filename']).stem}"
                f"_p{layout_page_no}_overlay.png",
                mime="image/png",
                key="dl_overlay",
            )

# ------------------------------------------------------------ structured text
with tab_text:
    filter_cols = st.columns(2)
    if len(page_numbers) > 1:
        text_page_no = filter_cols[0].selectbox(
            "Page", page_numbers, key="text_page"
        )
    else:
        text_page_no = page_numbers[0]

    available_types = region_types(result)
    selected_types = filter_cols[1].multiselect(
        "Region types",
        available_types,
        default=available_types,
        key="text_types",
    )

    rows = contexts_table(
        result, page_number=text_page_no, types=selected_types
    )
    st.dataframe(
        rows,
        hide_index=True,
        column_config={
            "text": st.column_config.TextColumn("text", width="large"),
        },
    )

    st.text_area(
        "Page text in reading order",
        value=page_text(result, text_page_no),
        height=260,
        key=f"page_text_{text_page_no}",
    )
    st.caption(
        "Table regions are currently flattened into a single line of text; "
        "cell structure is on the roadmap."
    )

# ---------------------------------------------------------------------- json
with tab_json:
    json_text = json.dumps(result, indent=2, ensure_ascii=False)
    st.download_button(
        "Download JSON",
        data=json_text.encode("utf-8"),
        file_name=f"{Path(summary['filename']).stem}.json",
        mime="application/json",
        key="dl_json",
    )
    st.json(result, expanded=1)
