from pathlib import Path
import json

from app.ingestion.pdf_loader import PDFLoader
from app.detection.document_detector import DocumentDetector
from app.preprocessing.image_preprocessor import ImagePreprocessor
from app.ocr.paddle_ocr import PaddleOCREngine
from app.structure.layout_analyzer import LayoutAnalyzer
from app.context.region_grouper import RegionGrouper
from app.context.context_builder import ContextBuilder


class DocumentPipeline:

    def __init__(self, dpi: int = 300, data_dir: str = "data"):

        self.data_dir = Path(data_dir)

        # Stage 1
        self.pdf_loader = PDFLoader(dpi=dpi)
        self.detector = DocumentDetector()
        self.preprocessor = ImagePreprocessor()
        self.ocr = PaddleOCREngine()

        # Stage 2
        self.layout_analyzer = LayoutAnalyzer()
        self.region_grouper = RegionGrouper()
        self.context_builder = ContextBuilder()

    def process(self, pdf_path: str):

        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"Input document not found: {pdf_path}"
            )

        # --------------------------------------------------
        # DIRECTORIES
        # --------------------------------------------------

        # Intermediate images are stored per document so that
        # processing a second file never overwrites the first.
        pages_dir = self.data_dir / "pages" / pdf_path.stem
        processed_dir = self.data_dir / "preprocessed" / pdf_path.stem
        output_dir = self.data_dir / "output"

        pages_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        processed_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # --------------------------------------------------
        # STAGE 1 — DOCUMENT DETECTION
        # --------------------------------------------------

        print("\n==============================")
        print("STAGE 1: DOCUMENT DETECTION")
        print("==============================")

        detection = self.detector.detect(
            str(pdf_path)
        )

        document_type = detection["document_type"]

        print(
            f"Document type: {document_type}"
        )

        # --------------------------------------------------
        # NATIVE TEXT
        # --------------------------------------------------

        native_pages = self.pdf_loader.extract_native_text(
            str(pdf_path)
        )

        # --------------------------------------------------
        # RENDER PDF PAGES
        # --------------------------------------------------

        pages = self.pdf_loader.render_pages(
            str(pdf_path),
            str(pages_dir)
        )

        native_element_pages = (
            self.pdf_loader.extract_native_elements(
                str(pdf_path),
                pages
            )
        )

        document_result = {

            "document": {
                "filename": pdf_path.name,
                "document_type": document_type,
                "page_count": len(pages)
            },

            "pages": []
        }

        # ==================================================
        # PAGE PROCESSING
        # ==================================================

        for page in pages:

            page_number = page["page_number"]

            original_image = Path(page["image_path"]).as_posix()

            native_text = native_pages[
                page_number - 1
            ]["text"]

            native_elements = native_element_pages[
                page_number - 1
            ]["elements"]

            print(
                f"\nProcessing page "
                f"{page_number}/{len(pages)}"
            )

            # ----------------------------------------------
            # PAGE RESULT
            # ----------------------------------------------

            page_result = {

                "page_number": page_number,

                "image": original_image,

                "width": page["width"],
                "height": page["height"],

                "native_text": native_text,

                "processing_method": None,

                "elements": [],

                "layout": [],

                "contexts": []
            }

            # ==================================================
            # DIGITAL DOCUMENT
            # ==================================================

            if native_text.strip():

                print(
                    "  Using native PDF text extraction"
                )

                page_result[
                    "processing_method"
                ] = "native_pdf"

                page_result[
                    "elements"
                ] = native_elements

                print(
                    f"  Native text elements: "
                    f"{len(native_elements)}"
                )

            # ==================================================
            # SCANNED DOCUMENT
            # ==================================================

            else:

                print(
                    "  No native text found"
                )

                print(
                    "  Running image preprocessing + OCR"
                )

                processed_image = (
                    processed_dir
                    / f"page_{page_number}.png"
                )

                self.preprocessor.preprocess(
                    original_image,
                    str(processed_image)
                )

                ocr_data = self.ocr.process(
                    str(processed_image),
                    page_number
                )

                page_result[
                    "elements"
                ] = ocr_data

                page_result[
                    "processed_image"
                ] = processed_image.as_posix()

                page_result[
                    "processing_method"
                ] = "ocr"

                page_result[
                    "ocr"
                ] = ocr_data

                print(
                    f"  OCR elements: "
                    f"{len(ocr_data)}"
                )

            # ==================================================
            # STAGE 2 — LAYOUT ANALYSIS
            # ==================================================

            print(
                "  Running layout analysis"
            )

            layout_regions = (
                self.layout_analyzer.analyze(
                    original_image,
                    page_number
                )
            )

            page_result[
                "layout"
            ] = layout_regions

            print(
                f"  Layout regions: "
                f"{len(layout_regions)}"
            )

            # ==================================================
            # OCR + NATIVE TEXT HANDLING
            # ==================================================

            if page_result["processing_method"] == "native_pdf":

                print(
                    "  Creating text representation "
                    "from native PDF content"
                )

                # Native PDF text does not currently have
                # bounding boxes in our Stage-1 representation.
                #
                # We therefore preserve it as native_text.
                #
                # OCR/layout association is only performed
                # when OCR bounding boxes are available.

            # ==================================================
            # OCR ↔ LAYOUT ASSOCIATION
            # ==================================================

            if page_result["elements"]:

                print(
                    "  Associating OCR with layout regions"
                )

                grouped_regions = (
                    self.region_grouper.group(
                        page_result["elements"],
                        layout_regions
                    )
                )

                # ==================================================
                # STRUCTURED CONTEXT
                # ==================================================

                print(
                    "  Building structured context"
                )

                contexts = (
                    self.context_builder.build(
                        grouped_regions
                    )
                )

                page_result[
                    "contexts"
                ] = contexts

                print(
                    f"  Context regions: "
                    f"{len(contexts)}"
                )

            document_result[
                "pages"
            ].append(page_result)

        # ==================================================
        # SAVE OUTPUT
        # ==================================================

        output_file = (
            output_dir
            / f"{pdf_path.stem}.json"
        )

        with open(
            output_file,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                document_result,
                file,
                indent=2,
                ensure_ascii=False
            )

        print("\n==============================")
        print("DOCUMENT PROCESSING COMPLETE")
        print("==============================")

        print(
            f"Document: "
            f"{document_result['document']['filename']}"
        )

        print(
            f"Type: "
            f"{document_result['document']['document_type']}"
        )

        print(
            f"Pages: "
            f"{document_result['document']['page_count']}"
        )

        print(
            f"Output: "
            f"{output_file}"
        )

        return document_result