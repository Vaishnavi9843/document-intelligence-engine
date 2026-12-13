from typing import Any


class RegionGrouper:
    """
    Associates OCR elements with layout regions using
    bounding-box overlap.
    """

    def group(
        self,
        ocr_elements: list[dict],
        layout_regions: list[dict]
    ) -> list[dict]:

        grouped_regions = []

        for region in layout_regions:

            region_bbox = region["bbox"]

            matched_ocr = []

            for ocr in ocr_elements:

                ocr_bbox = ocr["bbox"]

                overlap = self._intersection_area(
                    region_bbox,
                    ocr_bbox
                )

                if overlap <= 0:
                    continue

                ocr_area = self._area(ocr_bbox)

                if ocr_area == 0:
                    continue

                overlap_ratio = overlap / ocr_area

                if overlap_ratio >= 0.3:
                    matched_ocr.append({
                        "text": ocr["text"],
                        "confidence": ocr["confidence"],
                        "bbox": ocr["bbox"],
                        "overlap_ratio": round(
                            overlap_ratio,
                            4
                        )
                    })

            grouped_regions.append({
                "page": region["page"],
                "type": region["type"],
                "confidence": region["confidence"],
                "bbox": region["bbox"],
                "ocr_elements": matched_ocr
            })

        # Words that fall outside every detected layout region would
        # otherwise be silently dropped. Keep them in an explicit
        # "unassigned" region so no extracted text is lost.
        unassigned = self._unassigned_elements(
            ocr_elements,
            grouped_regions
        )

        if unassigned:
            page = ocr_elements[0].get("page", 1)
            grouped_regions.append(
                self._build_unassigned_region(unassigned, page)
            )

        return grouped_regions

    @staticmethod
    def _unassigned_elements(
        ocr_elements: list[dict],
        grouped_regions: list[dict]
    ) -> list[dict]:

        assigned = {
            (element["text"], tuple(element["bbox"]))
            for region in grouped_regions
            for element in region["ocr_elements"]
        }

        return [
            {
                "text": ocr["text"],
                "confidence": ocr["confidence"],
                "bbox": ocr["bbox"],
                "overlap_ratio": 0.0
            }
            for ocr in ocr_elements
            if (ocr["text"], tuple(ocr["bbox"])) not in assigned
        ]

    @staticmethod
    def _build_unassigned_region(
        elements: list[dict],
        page: int
    ) -> dict:

        boxes = [element["bbox"] for element in elements]

        return {
            "page": page,
            "type": "unassigned",
            "confidence": 0.0,
            "bbox": [
                min(box[0] for box in boxes),
                min(box[1] for box in boxes),
                max(box[2] for box in boxes),
                max(box[3] for box in boxes)
            ],
            "ocr_elements": elements
        }

    @staticmethod
    def _area(bbox: list[int]) -> int:
        x1, y1, x2, y2 = bbox

        width = max(0, x2 - x1)
        height = max(0, y2 - y1)

        return width * height

    @staticmethod
    def _intersection_area(
        bbox_a: list[int],
        bbox_b: list[int]
    ) -> int:

        ax1, ay1, ax2, ay2 = bbox_a
        bx1, by1, bx2, by2 = bbox_b

        x1 = max(ax1, bx1)
        y1 = max(ay1, by1)
        x2 = min(ax2, bx2)
        y2 = min(ay2, by2)

        width = max(0, x2 - x1)
        height = max(0, y2 - y1)

        return width * height