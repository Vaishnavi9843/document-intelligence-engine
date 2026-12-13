"""Command-line entry point for the Document Intelligence Engine.

Examples
--------
    python run_pipeline.py data/input/sample.pdf
    python run_pipeline.py data/input/            # every PDF in a folder
    python run_pipeline.py report.pdf --dpi 200 --data-dir results
"""

import argparse
import sys
from pathlib import Path

from app.pipeline import DocumentPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the document intelligence pipeline on a PDF "
        "(or on every PDF inside a folder)."
    )
    parser.add_argument("input", help="Path to a PDF file or a folder of PDFs")
    parser.add_argument(
        "--dpi", type=int, default=300,
        help="Resolution used to render PDF pages (default: 300)",
    )
    parser.add_argument(
        "--data-dir", default="data",
        help="Where pages/, preprocessed/ and output/ are written "
        "(default: data)",
    )
    return parser


def collect_pdfs(input_path: Path) -> list[Path]:
    if input_path.is_dir():
        return sorted(input_path.glob("*.pdf"))
    return [input_path]


def main() -> int:
    args = build_parser().parse_args()
    input_path = Path(args.input)

    if not input_path.exists():
        print(f"Error: '{input_path}' does not exist.", file=sys.stderr)
        return 1

    pdfs = collect_pdfs(input_path)
    if not pdfs:
        print(f"Error: no PDF files found in '{input_path}'.", file=sys.stderr)
        return 1

    # Models are loaded once and reused for every document.
    pipeline = DocumentPipeline(dpi=args.dpi, data_dir=args.data_dir)

    for pdf in pdfs:
        pipeline.process(str(pdf))

    return 0


if __name__ == "__main__":
    sys.exit(main())
