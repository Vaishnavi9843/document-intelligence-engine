class ReadingOrder:

    def sort_regions(self, regions: list[dict]) -> list[dict]:
        return sorted(
            regions,
            key=lambda region: (
                # leftover "unassigned" text always goes last
                region["type"] == "unassigned",
                region["bbox"][1],
                region["bbox"][0]
            )
        )

    def sort_ocr_elements(
        self,
        elements: list[dict]
    ) -> list[dict]:

        return sorted(
            elements,
            key=lambda element: (
                element["bbox"][1],
                element["bbox"][0]
            )
        )