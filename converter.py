from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
import gc
import os
from pathlib import Path
import re
import shutil
from typing import Iterable

import pymupdf
import pymupdf4llm
from tqdm import tqdm

from config import ConversionConfig


@dataclass(frozen=True)
class ChunkTask:
    chunk_index: int
    start_page: int  # 0-based inclusive
    end_page: int    # 0-based exclusive
    checkpoint_path: Path


def _clean_markdown(text: str, image_dir: Path | None, output_dir: Path) -> str:
    """Normalize whitespace, de-hyphenate wrapped lines, and relativize image links."""
    # Rejoin words broken across line endings (e.g., "transfor-\nmation")
    text = re.sub(r"([a-zA-Z])-\n([a-z])", r"\1\2", text)

    # Collapse 3 or more consecutive blank lines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Convert absolute asset paths into clean relative Markdown links
    if image_dir is not None:
        rel_assets = os.path.relpath(image_dir, output_dir).replace("\\", "/")
        abs_prefix = str(image_dir.resolve()).replace("\\", "/")
        text = text.replace(abs_prefix, rel_assets)

    return text.strip()


def _process_chunk(task: ChunkTask, config: ConversionConfig) -> tuple[int, int]:
    """Worker entrypoint: converts one page slice and writes an atomic checkpoint."""
    if config.legacy_mode:
        pymupdf4llm.use_layout(False)

    page_indices = list(range(task.start_page, task.end_page))
    kwargs: dict = {
        "pages": page_indices,
        "write_images": config.extract_images,
        "page_separators": config.add_page_markers,
    }

    if config.extract_images:
        kwargs["image_path"] = str(config.image_dir)
        kwargs["image_format"] = config.image_format
        kwargs["dpi"] = config.image_dpi

    if not config.legacy_mode:
        kwargs["header"] = not config.strip_headers_footers
        kwargs["footer"] = not config.strip_headers_footers
        kwargs["use_ocr"] = config.use_ocr

    with pymupdf.open(str(config.pdf_path)) as doc:
        raw_md = pymupdf4llm.to_markdown(doc, **kwargs)

    cleaned_md = _clean_markdown(
        raw_md,
        config.image_dir if config.extract_images else None,
        config.output_md.parent,
    )

    # Atomic write prevents corrupted checkpoints if the process is killed
    tmp_path = task.checkpoint_path.with_suffix(".tmp")
    tmp_path.write_text(cleaned_md + "\n\n", encoding="utf-8")
    os.replace(tmp_path, task.checkpoint_path)

    del raw_md, cleaned_md
    gc.collect()
    return task.chunk_index, len(page_indices)


def _build_tasks(total_pages: int, config: ConversionConfig) -> list[ChunkTask]:
    tasks: list[ChunkTask] = []
    for idx, start in enumerate(range(0, total_pages, config.chunk_size)):
        end = min(start + config.chunk_size, total_pages)
        ckpt = config.checkpoint_dir / f"chunk_{idx:05d}_p{start + 1}-{end}.md"
        tasks.append(ChunkTask(idx, start, end, ckpt))
    return tasks


def _stream_merge(tasks: Iterable[ChunkTask], output_md: Path) -> None:
    """Stream checkpoints sequentially into the final Markdown file."""
    output_md.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = output_md.with_suffix(".md.tmp")

    with tmp_out.open("w", encoding="utf-8", buffering=1024 * 1024) as out_f:
        for task in tasks:
            with task.checkpoint_path.open("r", encoding="utf-8") as chunk_f:
                shutil.copyfileobj(chunk_f, out_f, length=1024 * 1024)

    os.replace(tmp_out, output_md)


def convert_pdf_to_markdown(config: ConversionConfig) -> Path:
    """Run the end-to-end resumable, parallel PDF-to-Markdown pipeline."""
    if not config.pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {config.pdf_path}")

    with pymupdf.open(str(config.pdf_path)) as doc:
        if doc.is_encrypted:
            raise ValueError(f"PDF is password-protected: {config.pdf_path}")
        total_pages = len(doc)

    if total_pages == 0:
        raise ValueError(f"PDF has no pages: {config.pdf_path}")

    config.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    if config.extract_images:
        config.image_dir.mkdir(parents=True, exist_ok=True)

    all_tasks = _build_tasks(total_pages, config)
    pending_tasks = [t for t in all_tasks if not t.checkpoint_path.exists()]
    already_done_pages = sum(
        t.end_page - t.start_page for t in all_tasks if t.checkpoint_path.exists()
    )

    if pending_tasks:
        with ProcessPoolExecutor(
            max_workers=config.max_workers,
            max_tasks_per_child=config.max_tasks_per_child,
        ) as pool:
            futures = {
                pool.submit(_process_chunk, task, config): task
                for task in pending_tasks
            }

            with tqdm(
                total=total_pages,
                initial=already_done_pages,
                desc=f"Converting {config.pdf_path.name}",
                unit="page",
            ) as pbar:
                for future in as_completed(futures):
                    task = futures[future]
                    try:
                        _, pages_done = future.result()
                        pbar.update(pages_done)
                    except Exception as exc:
                        raise RuntimeError(
                            f"Failed on pages {task.start_page + 1}-{task.end_page}: {exc}"
                        ) from exc

    _stream_merge(all_tasks, config.output_md)

    if not config.keep_checkpoints:
        shutil.rmtree(config.checkpoint_dir, ignore_errors=True)

    return config.output_md
