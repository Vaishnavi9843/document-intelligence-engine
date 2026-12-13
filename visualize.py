"""Draw the detected layout regions on top of a processed page.

Reads the JSON produced by ``run_pipeline.py`` and writes a PNG in which
every layout region is outlined and labelled with its type.

Examples
--------
    python visualize.py data/output/sample-scanned-invoice.json
    python visualize.py data/output/sample.json --page 1 --words
    python visualize.py out.json --image my_page.png --output overlay.png
"""

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

COLORS = {
    "paragraph_title": "#e6194b",
    "doc_title": "#e6194b",
    "text": "#3cb44b",
    "table": "#4363d8",
    "header": "#f58231",
    "footer": "#911eb4",
    "number": "#008080",
    "figure": "#f032e6",
    "image": "#f032e6",
}
DEFAULT_COLOR = "#808000"


def load_font(size: int):
    for name in ("DejaVuSans-Bold.ttf", "arial.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_overlay(image: Image.Image, page: dict, show_words: bool) -> Image.Image:
    image = image.convert("RGB")
    draw = ImageDraw.Draw(image, "RGBA")
    scale = max(image.width / 1000, 1)
    line_width = max(int(scale * 2), 2)
    font = load_font(int(14 * scale))

    if show_words:
        for element in page.get("elements", []):
            draw.rectangle(element["bbox"], outline=(120, 120, 120, 160), width=1)

    for region in page.get("layout", []):
        color = COLORS.get(region["type"], DEFAULT_COLOR)
        x1, y1, x2, y2 = region["bbox"]
        draw.rectangle([x1, y1, x2, y2], outline=color, width=line_width)

        label = f"{region['type']} {region['confidence']:.2f}"
        left, top, right, bottom = draw.textbbox((x1, y1), label, font=font)
        pad = 3
        label_h = bottom - top + 2 * pad
        label_y = y1 - label_h if y1 - label_h > 0 else y1
        draw.rectangle(
            [x1, label_y, x1 + (right - left) + 2 * pad, label_y + label_h],
            fill=color,
        )
        draw.text((x1 + pad, label_y + pad), label, fill="white", font=font)
    return image


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("json_file", help="JSON produced by run_pipeline.py")
    parser.add_argument("--page", type=int, default=1, help="Page number (default 1)")
    parser.add_argument("--image", help="Override the page image path stored in the JSON")
    parser.add_argument("--output", help="Output PNG (default: <json name>_p<page>_overlay.png)")
    parser.add_argument("--words", action="store_true",
                        help="Also draw word-level boxes in grey")
    args = parser.parse_args()

    json_path = Path(args.json_file)
    document = json.loads(json_path.read_text(encoding="utf-8"))

    pages = {p["page_number"]: p for p in document["pages"]}
    if args.page not in pages:
        print(f"Page {args.page} not found (document has {len(pages)} page(s)).",
              file=sys.stderr)
        return 1
    page = pages[args.page]

    # Older JSON files may contain Windows-style backslash paths.
    image_path = Path((args.image or page["image"]).replace("\\", "/"))
    if not image_path.exists():
        print(f"Page image not found: {image_path}\n"
              f"Re-run the pipeline or pass --image.", file=sys.stderr)
        return 1

    overlay = draw_overlay(Image.open(image_path), page, args.words)

    output = Path(args.output) if args.output else json_path.with_name(
        f"{json_path.stem}_p{args.page}_overlay.png"
    )
    overlay.save(output)
    print(f"Saved {output}  ({len(page.get('layout', []))} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
