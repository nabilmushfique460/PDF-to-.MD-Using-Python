import argparse
from pathlib import Path

from config import ConversionConfig
from converter import convert_pdf_to_markdown


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert large PDFs to Markdown with chunked parallelism and resumable checkpoints."
    )
    parser.add_argument("input_pdf", type=Path, help="Path to source PDF")
    parser.add_argument(
        "-o", "--output", type=Path, default=None, help="Destination .md path"
    )
    parser.add_argument(
        "--chunk-size", type=int, default=20, help="Pages per worker batch (default: 20)"
    )
    parser.add_argument(
        "--workers", type=int, default=4, help="Parallel worker processes (default: 4)"
    )
    parser.add_argument(
        "--extract-images", action="store_true", help="Save figures to an assets folder"
    )
    parser.add_argument(
        "--ocr", action="store_true", help="Enable Tesseract OCR on scanned pages"
    )
    parser.add_argument(
        "--legacy-mode",
        action="store_true",
        help="Disable ML layout engine for lowest RAM footprint",
    )
    parser.add_argument(
        "--page-markers",
        action="store_true",
        help="Insert page separator markers into output",
    )
    parser.add_argument(
        "--keep-checkpoints",
        action="store_true",
        help="Retain per-chunk .md files after merging",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_md = args.output or args.input_pdf.with_suffix(".md")

    config = ConversionConfig(
        pdf_path=args.input_pdf,
        output_md=output_md,
        chunk_size=args.chunk_size,
        max_workers=args.workers,
        extract_images=args.extract_images,
        use_ocr=args.ocr,
        legacy_mode=args.legacy_mode,
        add_page_markers=args.page_markers,
        keep_checkpoints=args.keep_checkpoints,
    )

    result = convert_pdf_to_markdown(config)
    print(f"Done: {result} ({result.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()