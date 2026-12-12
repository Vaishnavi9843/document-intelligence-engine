from app.context.reading_order import ReadingOrder


class ContextBuilder:

    def __init__(self):
        self.reading_order = ReadingOrder()

    def build(
        self,
        grouped_regions: list[dict]
    ) -> list[dict]:

        regions = self.reading_order.sort_regions(
            grouped_regions
        )

        contexts = []

        for index, region in enumerate(regions):

            ocr_elements = self.reading_order.sort_ocr_elements(
                region["ocr_elements"]
            )

            text_parts = [
                element["text"]
                for element in ocr_elements
            ]

            context_text = " ".join(text_parts)

            contexts.append({
                "region_id": (
                    f"page{region['page']}"
                    f"_region{index + 1}"
                ),
                "page": region["page"],
                "type": region["type"],
                "confidence": region["confidence"],
                "bbox": region["bbox"],
                "text": context_text,
                "elements": ocr_elements
            })

        return contexts