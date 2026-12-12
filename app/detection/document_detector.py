from pathlib import Path
import pymupdf


class DocumentDetector:
    """
    Determine whether a PDF contains usable native text.
    """

    def detect(self, pdf_path: str) -> dict:

        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        document = pymupdf.open(pdf_path)

        page_results = []

        try:

            for page_index, page in enumerate(document):

                text = page.get_text("text").strip()

                page_results.append({
                    "page_number": page_index + 1,
                    "has_native_text": bool(text),
                    "character_count": len(text)
                })

        finally:
            document.close()

        text_pages = sum(
            1
            for page in page_results
            if page["has_native_text"]
        )

        total_pages = len(page_results)

        if text_pages == 0:
            document_type = "scanned"

        elif text_pages == total_pages:
            document_type = "digital"

        else:
            document_type = "mixed"

        return {
            "document_type": document_type,
            "total_pages": total_pages,
            "text_pages": text_pages,
            "pages": page_results
        }