# Document Intelligence Engine

A pipeline that converts scanned and digital PDFs (invoices, forms, reports) into structured, position-aware text, built as the foundation for LLM-based field extraction and document Q&A.

Given a PDF, the engine detects whether it has a text layer, runs OCR when it doesn't, detects layout regions (titles, text blocks, tables, headers), and outputs reading-ordered JSON where every piece of text keeps its page, bounding box and confidence.

## Features

- Detects whether a PDF is **digital**, **scanned** or **mixed**
- Extracts native text with word-level bounding boxes from digital PDFs
- Preprocesses scanned pages (OpenCV) and runs **PaddleOCR** to get text, boxes and confidence scores
- Detects layout regions using **PP-DocLayout_plus-L**
- Groups text into layout regions and sorts it in reading order
- Saves everything as structured JSON

## Pipeline

```
PDF → Detect type → Render pages (300 DPI)
        ├─ has text layer → native words + boxes
        └─ no text layer  → preprocess → PaddleOCR
                      ↓
        Layout analysis → group text into regions → reading order → JSON
```

## Project Structure

```
document-intelligence-engine/
├── app/
│   ├── pipeline.py                # DocumentPipeline: runs all stages
│   ├── ingestion/pdf_loader.py    # page rendering, native text and words
│   ├── detection/document_detector.py
│   ├── preprocessing/image_preprocessor.py
│   ├── ocr/paddle_ocr.py
│   ├── structure/layout_analyzer.py
│   └── context/
│       ├── region_grouper.py      # matches text to layout regions
│       ├── reading_order.py
│       └── context_builder.py
├── data/
│   ├── input/                     # sample PDFs
│   ├── pages/                     # rendered pages (generated)
│   ├── preprocessed/              # OCR-ready images (generated)
│   └── output/                    # result JSON (generated)
├── tests/
├── run_pipeline.py                # CLI entry point
└── test_context.py                # demo: OCR → layout → context on one image
```

## Installation

**Requirements:** Python 3.12. First run downloads the PaddleOCR/PaddleX model weights, so an internet connection is needed.

```bash
git clone https://github.com/Vaishnavi9843/document-intelligence-engine.git
cd document-intelligence-engine

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install paddlepaddle paddleocr paddlex pymupdf opencv-python numpy pillow
```

Developed with: `paddleocr 3.7.0`, `paddlepaddle 3.2.2`, `paddlex 3.7.2`, `pymupdf 1.28.2`.

## Usage

```bash
python run_pipeline.py data/input/sample-scanned-invoice.pdf
```

Output is written to `data/output/<file name>_stage2.json`.

To use it in code:

```python
from app.pipeline import DocumentPipeline

result = DocumentPipeline().process("data/input/sample.pdf")
for ctx in result["pages"][0]["contexts"]:
    print(ctx["region_id"], ctx["type"], ctx["text"])
```

## Output Format

```json
{
  "document": { "filename": "sample.pdf", "document_type": "digital", "page_count": 1 },
  "pages": [
    {
      "page_number": 1,
      "width": 2481,
      "height": 3508,
      "processing_method": "native_pdf",
      "elements": [ { "page": 1, "text": "...", "confidence": 1.0, "bbox": [x1, y1, x2, y2] } ],
      "layout":   [ { "page": 1, "type": "paragraph_title", "confidence": 0.66, "bbox": [x1, y1, x2, y2] } ],
      "contexts": [
        {
          "region_id": "page1_region1",
          "type": "paragraph_title",
          "bbox": [x1, y1, x2, y2],
          "text": "Larkfield Stationers",
          "elements": []
        }
      ]
    }
  ]
}
```

- `processing_method` is `native_pdf` or `ocr`.
- `contexts` holds the final reading-ordered text per layout region.
- All bounding boxes are in rendered-page pixel coordinates.

## Status and Roadmap

**Done**
- PDF ingestion, document-type detection, preprocessing, OCR
- Layout analysis, region grouping, reading order, structured JSON

**Next**
- [ ] Document classification
- [ ] LLM/VLM field extraction into schema-based JSON (invoice number, date, vendor, line items, totals)
- [ ] Table structure extraction (rows and columns)
- [ ] Validation and confidence scoring, with source evidence for each field
- [ ] Embeddings, Qdrant and RAG question answering
- [ ] FastAPI backend, PostgreSQL storage, React UI, Docker
- [ ] Unit tests and accuracy evaluation (CER/WER, precision/recall/F1)

## Known Limitations

- Tables are detected as regions, but cells are not yet reconstructed.
- Reading order is a simple top-to-bottom, left-to-right sort and may mis-order multi-column pages.
- Preprocessing has no deskewing, and OCR orientation correction is turned off.
- No automated tests or `requirements.txt` yet.
