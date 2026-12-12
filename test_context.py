from app.ocr.paddle_ocr import PaddleOCREngine
from app.structure.layout_analyzer import LayoutAnalyzer
from app.context.region_grouper import RegionGrouper
from app.context.context_builder import ContextBuilder


def main():

    image_path = "data/pages/page_1.png"

    print("Running OCR...")

    ocr = PaddleOCREngine()

    ocr_elements = ocr.process(
        image_path,
        page_number=1
    )

    print(
        f"OCR elements: {len(ocr_elements)}"
    )

    print("\nRunning layout analysis...")

    layout = LayoutAnalyzer()

    regions = layout.analyze(
        image_path,
        page_number=1
    )

    print(
        f"Layout regions: {len(regions)}"
    )

    print("\nGrouping OCR with layout...")

    grouper = RegionGrouper()

    grouped = grouper.group(
        ocr_elements,
        regions
    )

    print("\nBuilding structured context...")

    builder = ContextBuilder()

    contexts = builder.build(grouped)

    print("\n==============================")
    print("STRUCTURED CONTEXT")
    print("==============================")

    for context in contexts:

        print(
            f"\n[{context['region_id']}] "
            f"{context['type']}"
        )

        print(
            f"BBox: {context['bbox']}"
        )

        print(
            f"Text: {context['text']}"
        )


if __name__ == "__main__":
    main()