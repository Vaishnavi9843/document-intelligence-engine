from pathlib import Path
from paddlex import create_model


class LayoutAnalyzer:
    def __init__(self):
        self.model = create_model(
            model_name="PP-DocLayout_plus-L"
        )

    def analyze(self, image_path: str, page_number: int) -> list[dict]:
        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        results = self.model.predict(str(image_path))

        return self._normalize(results, page_number)

    def _normalize(self, results, page_number: int) -> list[dict]:
        regions = []

        for result in results:
            boxes = result["boxes"]

            for box in boxes:
                coordinate = box["coordinate"]

                regions.append({
                    "page": page_number,
                    "type": box["label"],
                    "confidence": float(box["score"]),
                    "bbox": [
                        int(coordinate[0]),
                        int(coordinate[1]),
                        int(coordinate[2]),
                        int(coordinate[3])
                    ]
                })

        return regions