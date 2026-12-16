from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class ConversionConfig:
    pdf_path: Path
    output_md: Path
    chunk_size: int = 20
    max_workers: int = max(1, (os.cpu_count() or 2) - 1)
    max_tasks_per_child: int = 5  # Recycles workers to prevent native RAM creep
    extract_images: bool = False
    image_dpi: int = 150
    image_format: str = "png"
    strip_headers_footers: bool = True
    add_page_markers: bool = False
    legacy_mode: bool = False  # Low-RAM mode: disables ML layout detection
    use_ocr: bool = False      # Enable only if PDF contains scanned pages
    keep_checkpoints: bool = False

    @property
    def checkpoint_dir(self) -> Path:
        return self.output_md.parent / f".{self.output_md.stem}_chunks"

    @property
    def image_dir(self) -> Path:
        return self.output_md.parent / f"{self.output_md.stem}_assets"