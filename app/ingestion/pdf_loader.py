from pathlib import Path
import pymupdf


class PDFLoader:

    def __init__(self, dpi: int = 300):
        self.dpi = dpi

    def get_page_count(self, pdf_path: str) -> int:

        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        document = pymupdf.open(pdf_path)

        try:
            return len(document)

        finally:
            document.close()

    def extract_native_text(
        self,
        pdf_path: str
    ) -> list[dict]:

        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        document = pymupdf.open(pdf_path)

        pages = []

        try:

            for page_index, page in enumerate(document):

                text = page.get_text("text")

                pages.append({
                    "page_number": page_index + 1,
                    "text": text.strip()
                })

        finally:
            document.close()

        return pages

    def extract_native_elements(
        self,
        pdf_path: str,
        rendered_pages: list[dict]
    ) -> list[dict]:

        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        document = pymupdf.open(pdf_path)

        pages = []

        try:

            for page_index, page in enumerate(document):

                rendered_page = rendered_pages[
                    page_index
                ]

                scale_x = (
                    rendered_page["width"]
                    / page.rect.width
                )

                scale_y = (
                    rendered_page["height"]
                    / page.rect.height
                )

                words = page.get_text("words")

                elements = []

                for word in words:

                    x0, y0, x1, y1, text = word[:5]

                    text = text.strip()

                    if not text:
                        continue

                    elements.append({
                        "page": page_index + 1,
                        "text": text,
                        "confidence": 1.0,
                        "bbox": [
                            int(x0 * scale_x),
                            int(y0 * scale_y),
                            int(x1 * scale_x),
                            int(y1 * scale_y)
                        ],
                        "source": "native_pdf"
                    })

                pages.append({
                    "page_number": page_index + 1,
                    "elements": elements
                })

        finally:
            document.close()

        return pages

    def render_pages(
        self,
        pdf_path: str,
        output_dir: str
    ) -> list[dict]:

        pdf_path = Path(pdf_path)
        output_dir = Path(output_dir)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        document = pymupdf.open(pdf_path)

        pages = []

        try:

            for page_index, page in enumerate(document):

                pixmap = page.get_pixmap(
                    dpi=self.dpi,
                    colorspace=pymupdf.csRGB,
                    alpha=False
                )

                output_path = (
                    output_dir
                    / f"page_{page_index + 1}.png"
                )

                pixmap.save(
                    str(output_path)
                )

                pages.append({
                    "page_number": page_index + 1,
                    "image_path": str(output_path),
                    "width": pixmap.width,
                    "height": pixmap.height
                })

        finally:
            document.close()

        return pages