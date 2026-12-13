# Document Intelligence Engine

A modular Python pipeline that turns PDF documents, digital or scanned, into **structured, layout-aware JSON**. It detects what kind of PDF it is given, extracts text with word-level bounding boxes, finds the page layout (titles, paragraphs, tables, headers, footers), and groups the text into ordered regions that downstream tools, such as search, RAG or field extraction, can use directly.

> **Status:** Work in progress (final-year project). The ingestion → OCR → layout → structured-context stages are implemented and tested. Field-level extraction and a UI are on the [roadmap](#roadmap).

![Layout detection on a scanned invoice](docs/images/layout_overlay.png)

*Detected layout regions on a scanned invoice, drawn by `visualize.py`. Each box is labelled with its region type and the layout model's confidence.*

---

## Table of contents

- [Features](#features)
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Output format](#output-format)
- [Sample results](#sample-results)
- [Running the tests](#running-the-tests)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Tech stack and acknowledgements](#tech-stack-and-acknowledgements)

---

## Features

- **Automatic document-type detection:** classifies each PDF as `digital`, `scanned` or `mixed` by checking every page for a native text layer.
- **Two extraction paths, chosen per page:**
  - *Digital pages* use the embedded text layer, with exact word boxes and no OCR errors.
  - *Scanned pages* are cleaned up with OpenCV and read with PaddleOCR.
- **Layout analysis:** the `PP-DocLayout_plus-L` model locates titles, text blocks, tables, headers, footers and page numbers.
- **Region grouping:** every word is assigned to the layout region it overlaps, then ordered top-to-bottom, left-to-right.
- **No silent data loss:** words that fall outside every detected region are kept in an explicit `unassigned` region instead of being dropped.
- **Machine-friendly JSON** with page size, processing method, bounding boxes and confidence scores at every level.
- **Visual debugging:** `visualize.py` draws the detected regions over the page image.
- **Batch mode:** pass a single PDF or a whole folder. Models are loaded once and reused.

## How it works

```mermaid
flowchart LR
    A[PDF] --> B[Document detection<br/>digital / scanned / mixed]
    B --> C[Render pages<br/>PNG @ 300 DPI]
    C --> D{Native text<br/>on this page?}
    D -- yes --> E[Native word boxes<br/>PyMuPDF]
    D -- no --> F[Preprocess<br/>OpenCV] --> G[OCR<br/>PaddleOCR]
    C --> H[Layout analysis<br/>PP-DocLayout_plus-L]
    E --> I[Region grouping<br/>box overlap ≥ 30%]
    G --> I
    H --> I
    I --> J[Reading order<br/>+ context building]
    J --> K[(Structured JSON)]
```

| Stage | Module | What it does |
|---|---|---|
| Detection | `app/detection/document_detector.py` | Counts pages with a text layer to label the PDF `digital`, `scanned` or `mixed`. |
| Ingestion | `app/ingestion/pdf_loader.py` | Renders pages to PNG (default 300 DPI), extracts native text and word boxes, and scales the boxes to image pixels. |
| Preprocessing | `app/preprocessing/image_preprocessor.py` | Grayscale → light Gaussian blur → adaptive thresholding, for scanned pages only. |
| OCR | `app/ocr/paddle_ocr.py` | Runs PaddleOCR and normalises the output to `{text, confidence, bbox}`. |
| Layout | `app/structure/layout_analyzer.py` | Runs the PaddleX layout model to get typed regions with boxes and confidences. |
| Grouping | `app/context/region_grouper.py` | Assigns each word to a region if at least 30% of the word box lies inside it, and collects leftovers in `unassigned`. |
| Context | `app/context/reading_order.py`, `context_builder.py` | Sorts regions and words into reading order and builds the final text for each region. |
| Orchestration | `app/pipeline.py` | Runs all stages page by page and writes the JSON file. |

## Project structure

```
document-intelligence-engine/
├── app/
│   ├── pipeline.py              # DocumentPipeline: runs every stage
│   ├── detection/               # digital vs scanned vs mixed
│   ├── ingestion/               # PDF rendering + native text extraction
│   ├── preprocessing/           # OpenCV image cleanup
│   ├── ocr/                     # PaddleOCR wrapper
│   ├── structure/               # layout analysis
│   └── context/                 # grouping, reading order, context building
├── data/
│   ├── input/                   # sample PDFs
│   └── output/                  # generated JSON (one sample is committed)
├── docs/images/                 # README images
├── tests/                       # pytest unit tests
├── run_pipeline.py              # command-line entry point
├── visualize.py                 # draws layout regions on a page image
├── streamlit_app.py             # web demo (Streamlit)
├── requirements.txt
├── requirements-dev.txt
└── requirements-ui.txt
```

## Installation

The project was developed and tested on **Python 3.12 on Windows**. An internet connection is required on first run, when PaddleOCR and PaddleX download their model files.

```bash
# 1. Clone
git clone https://github.com/Vaishnavi9843/document-intelligence-engine.git
cd document-intelligence-engine

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell / cmd)
# source .venv/bin/activate     # Linux / macOS

# 3. Install dependencies
pip install -r requirements.txt
```

The default `paddlepaddle` package runs on CPU, so no GPU is required. Expect the first run to take noticeably longer while models download.

## Usage

### Run the pipeline

```bash
# One file
python run_pipeline.py data/input/sample.pdf

# Every PDF in a folder
python run_pipeline.py data/input/

# Lower render resolution (faster, less accurate) and custom output location
python run_pipeline.py report.pdf --dpi 200 --data-dir results
```

| Option | Default | Description |
|---|---|---|
| `input` | n/a | A PDF file, or a folder containing PDFs. |
| `--dpi` | `300` | Resolution used to render pages for OCR and layout analysis. |
| `--data-dir` | `data` | Base folder for generated `pages/`, `preprocessed/` and `output/`. |

Results are written to `data/output/<pdf-name>.json`. Rendered pages go to `data/pages/<pdf-name>/` and cleaned scans to `data/preprocessed/<pdf-name>/`, so processing one document never overwrites another.

### Visualise the layout

```bash
python visualize.py data/output/sample-scanned-invoice.json              # → …_p1_overlay.png
python visualize.py data/output/sample-scanned-invoice.json --words      # also draw word boxes
python visualize.py out.json --page 2 --output page2.png
```

The page image is read from the JSON. Use `--image` to point at a different file if it has moved.

### Use it from Python

```python
from app.pipeline import DocumentPipeline

pipeline = DocumentPipeline(dpi=300)
result = pipeline.process("data/input/sample-scanned-invoice.pdf")

for context in result["pages"][0]["contexts"]:
    print(context["type"], "→", context["text"][:60])
```

## Sample documents

| File | Type | What it shows |
|---|---|---|
| `data/input/sample.pdf` | Digital, 1 page | Native text layer is used; no OCR needed. |
| `data/input/sample-scanned-invoice.pdf` | Scanned, 1 page | Image cleanup, OCR and layout detection. |
| `data/input/sample-multipage-invoice.pdf` | Digital, 3 pages | A 54-line invoice whose table continues across pages with a repeated header; the totals are on the last page. |

All three are synthetic, fictional documents made for testing. The multi-page invoice is internally consistent (subtotal ₹227,515.00 + 18% GST ₹40,952.70 = total ₹268,467.70), so you can check the extracted text against known values.

## Web demo (Streamlit)

An interactive demo lets you pick a sample (or upload a PDF), run the pipeline and explore the result without touching the command line.

```bash
pip install -r requirements-ui.txt
streamlit run streamlit_app.py
```

The app opens at <http://localhost:8501>.

1. Choose a sample or upload a PDF in the sidebar, pick a render resolution, and click **Analyze document**.
2. **Overview:** document type, page count, word and region counts, and a per-page summary.
3. **Layout:** the page with every detected region outlined and labelled; optionally show word boxes; download the overlay as a PNG.
4. **Structured text:** regions in reading order, filterable by page and region type.
5. **JSON:** the full result, with a download button.

Notes:

- The first analysis downloads the OCR and layout models, so it can take a few minutes. Later runs reuse the loaded models.
- Lower resolutions (150 or 200 DPI) are faster; 300 DPI matches the command-line default.
- The demo writes its page images and JSON to your system temp folder, so it never modifies files in the repository.
- The UI is covered by automated tests that run it against a stand-in pipeline (`tests/test_streamlit_app.py`).

## Output format

Each run produces one JSON file:

```jsonc
{
  "document": {
    "filename": "sample-scanned-invoice.pdf",
    "document_type": "scanned",          // digital | scanned | mixed
    "page_count": 1
  },
  "pages": [
    {
      "page_number": 1,
      "image": "data/pages/sample-scanned-invoice/page_1.png",
      "width": 2481,
      "height": 3509,
      "processing_method": "ocr",        // native_pdf | ocr
      "native_text": "",
      "elements":  [ /* every word: text, confidence, bbox */ ],
      "layout":    [ /* every region: type, confidence, bbox */ ],
      "contexts":  [ /* regions with their words, in reading order */ ]
    }
  ]
}
```

A single entry from `contexts`. Boxes are `[x1, y1, x2, y2]` in pixels of the rendered page:

```json
{
  "region_id": "page1_region2",
  "page": 1,
  "type": "paragraph_title",
  "confidence": 0.5166,
  "bbox": [1839, 242, 2270, 309],
  "text": "TAX INVOICE",
  "elements": [
    {
      "text": "TAX INVOICE",
      "confidence": 0.9998,
      "bbox": [1841, 243, 2278, 314],
      "overlap_ratio": 0.9126
    }
  ]
}
```

Region `type` is one of the layout model's labels (`text`, `paragraph_title`, `table`, `header`, `footer`, `number`, …) or `unassigned` for words that no region covered. `confidence` on a region is the layout model's confidence. `confidence` on a word is the OCR confidence (always `1.0` for native PDF text).

A full example is committed at [`data/output/sample-scanned-invoice.json`](data/output/sample-scanned-invoice.json).

## Sample results

On the included scanned invoice (A4 page, 300 DPI):

| Metric | Value |
|---|---|
| Document type detected | `scanned` |
| Words recognised | 63 |
| Mean OCR confidence | 98.6% |
| Layout regions detected | 11 (5 text, 3 titles, 1 table, 1 footer, 1 page number) |
| Words preserved in structured output | 63 of 63 (9 of them in the `unassigned` region) |

These numbers describe a single clean, synthetic sample. They are **not a benchmark**. See [Known limitations](#known-limitations).

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover region grouping (including the `unassigned` fallback and overlap threshold), reading order, context building, digital/scanned detection and PDF rendering. They do not need the OCR or layout models, so they run in under a second.

## Known limitations

This is an honest list of where the current version falls short.

- **Tables are not parsed into rows and columns.** A table is detected as a region, but its text is a single string sorted by position, so cells can be out of order (for example, row numbers drift away from their row).
- **Reading order is a simple top-to-bottom, left-to-right sort.** It will mis-order multi-column documents such as papers and newspapers.
- **Regions can be missed by the layout model.** On the sample invoice, the invoice number/date block was not detected as a region. Its words are preserved in `unassigned` rather than lost, but they lack a type.
- **OCR is not perfect.** On the sample, the OCR read the GST rate "18%" as "1.8%". Preprocessing (adaptive thresholding is applied to every scanned page) can help noisy scans but may hurt clean or colour ones.
- **English-oriented OCR.** PaddleOCR is used with its default language setting. Hindi and other languages need configuration that is not yet exposed.
- **PDF input only.** Standalone images (PNG/JPG) and DOCX are not accepted yet.
- **No field extraction.** The output is structured text, not named fields like `invoice_number` or `total`.
- **No formal evaluation.** There is no ground-truth dataset, accuracy metric or speed benchmark yet. The shipped samples are two synthetic documents.
- **Native-PDF layout is run on the rendered image**, which works but is slower than needed for digital documents.

## Roadmap

- [ ] Table structure recognition (rows, columns, cells → HTML/CSV)
- [ ] Smarter reading order for multi-column layouts
- [ ] Key-value / field extraction (invoice number, dates, totals) from the structured context
- [ ] Multi-language OCR selection
- [ ] Image input (PNG/JPG) and batch reporting
- [ ] Evaluation set with accuracy and speed metrics
- [x] Web UI for upload and visual review (Streamlit)

## Tech stack and acknowledgements

- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) for text detection and recognition
- [PaddleX](https://github.com/PaddlePaddle/PaddleX) for the `PP-DocLayout_plus-L` layout model
- [PyMuPDF](https://pymupdf.readthedocs.io/) for PDF parsing and page rendering
- [OpenCV](https://opencv.org/) for image preprocessing
- [Pillow](https://python-pillow.org/) for the visualisation overlay
- The sample invoice is a fictional specimen document made for testing (CC0).

## Author

Built by [Vaishnavi](https://github.com/Vaishnavi9843) as a final-year project.
