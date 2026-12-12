from paddleocr import PaddleOCR


class PaddleOCREngine:

    def __init__(self):

        self.ocr = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            engine="paddle"
        )

    def process(
        self,
        image_path: str,
        page_number: int
    ) -> list[dict]:

        results = self.ocr.predict(image_path)

        return self._normalize(
            results,
            page_number
        )

    def _normalize(
        self,
        results,
        page_number: int
    ) -> list[dict]:

        normalized = []

        for result in results:

            # PaddleOCR 3.x OCRResult
            texts = result["rec_texts"]
            scores = result["rec_scores"]
            boxes = result["rec_boxes"]

            for text, score, box in zip(
                texts,
                scores,
                boxes
            ):

                text = text.strip()

                if not text:
                    continue

                normalized.append({
                    "page": page_number,

                    "text": text,

                    "confidence": float(score),

                    "bbox": [
                        int(box[0]),
                        int(box[1]),
                        int(box[2]),
                        int(box[3])
                    ]
                })

        return normalized