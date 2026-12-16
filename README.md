# PDF to Markdown Converter in Python (Fast, Parallel & Resumable)

Convert large PDF files to clean, structured Markdown (`.md`) in Python using multi-core chunked parallelism, crash-safe checkpoints, image extraction, and optional OCR — ready for Obsidian, Notion, documentation sites, and **LLM / RAG pipelines**.

[![Python 3.11+ Required](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Powered by PyMuPDF4LLM](https://img.shields.io/badge/Engine-PyMuPDF4LLM-009688)](https://pypi.org/project/pymupdf4llm/)
[![Parallel Multiprocessing](https://img.shields.io/badge/Architecture-Parallel%20%26%20Resumable-5C6BC0)](#how-it-works)
[![Tesseract OCR Ready](https://img.shields.io/badge/OCR-Tesseract%20Supported-FF7043)](#step-4-common-everyday-recipes)
[![MIT License](https://img.shields.io/badge/License-MIT-2E7D32)](LICENSE)

---

**Table of Contents**
- [Key Features](#key-features)
- [Quick Start User Guide](#quick-start-user-guide)
- [Command-Line Options](#command-line-options)
- [Python API for LLM and RAG Pipelines](#python-api-for-llm-and-rag-pipelines)
- [How It Works](#how-it-works)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Project Structure](#project-structure)
- [License](#license)
- [Author and Verified Links](#author-and-verified-links)

---

## Key Features

- **Multi-Core Parallel Conversion:** Splits large PDFs into page batches (`--chunk-size`) and converts them concurrently across CPU cores using `ProcessPoolExecutor`.
- **Bounded RAM on 1,000+ Page PDFs:** Automatically recycles worker processes every 5 batches (`max_tasks_per_child=5`) and offers `--legacy-mode` so massive textbooks and manuals convert without exhausting memory.
- **Crash-Safe Resumable Checkpoints:** Writes each batch atomically (`.tmp` swap) to a hidden chunk directory. If a long conversion is interrupted, re-running the exact same command skips completed pages and resumes instantly.
- **Clean, LLM-Ready Markdown:** Powered by `pymupdf4llm` with automatic word de-hyphenation across line breaks, header/footer stripping, and excess blank-line cleanup.
- **Figure Extraction & Scanned PDF OCR:** Optionally saves embedded figures as `150 DPI` PNGs with relative Markdown links (`--extract-images`) and supports Tesseract OCR for scanned pages (`--ocr`).

---

## Quick Start User Guide

Follow these 4 simple steps to convert any PDF into a `.md` file on Windows, macOS, or Linux.

### Step 1: Check Prerequisites

1. Install **Python 3.11 or newer** ([download Python](https://www.python.org/downloads/)). Verify in your terminal:
   ```bash
   python --version
   ```
2. *(Optional — only for scanned/image-only PDFs)* Install **Tesseract OCR** and add it to your system `PATH` if you plan to use the `--ocr` flag.

### Step 2: Download and Install

Open your terminal (or IDE terminal in VS Code / PyCharm) and run:

```bash
git clone https://github.com/nabilmushfique460/PDF-to-.MD-Using-Python.git
cd PDF-to-.MD-Using-Python
```

Create a virtual environment and install the required packages:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Convert Your First PDF

Place your PDF inside the folder (or pass its full path) and run:

```bash
python cli.py "example.pdf"
```

- Replace `example.pdf` with your actual PDF file name.
- By default, this creates `example.md` right next to your PDF.

Want to choose a custom output file name? Add `-o`:

```bash
python cli.py "example.pdf" -o "output.md"
```

### Step 4: Common Everyday Recipes

**1. Convert a large book or manual faster (4 workers, 25 pages per batch):**
```bash
python cli.py "example.pdf" -o "output.md" --workers 4 --chunk-size 25
```

**2. Extract images and diagrams alongside the Markdown:**
```bash
python cli.py "research-paper.pdf" -o "paper.md" --extract-images
```
*(Creates `paper.md` and saves figures into `paper_assets/` with clean relative image links.)*

**3. Convert a scanned PDF using Tesseract OCR:**
```bash
python cli.py "scanned-document.pdf" -o "scanned.md" --ocr
```

**4. Low-RAM mode for older laptops or very heavy PDFs:**
```bash
python cli.py "huge-manual.pdf" -o "manual.md" --legacy-mode --workers 2 --chunk-size 15
```

**5. Resume an interrupted conversion:**
If you pressed `Ctrl+C` or your machine restarted mid-run, simply run the **exact same command** again. Completed page chunks in `.<output_name>_chunks/` are detected automatically and skipped.

---

## Command-Line Options

| Argument / Flag | Default | Description |
| :--- | :--- | :--- |
| `input_pdf` | *(Required)* | Path to the source `.pdf` file. |
| `-o`, `--output` | `<input_pdf>.md` | Destination `.md` file path. |
| `--workers` | `4` | Number of parallel worker processes. |
| `--chunk-size` | `20` | Number of PDF pages processed per worker batch. |
| `--extract-images` | `Off` | Extract embedded figures as `150 DPI` PNGs into `<output_stem>_assets/`. |
| `--ocr` | `Off` | Enable Tesseract OCR on scanned pages (when not using `--legacy-mode`). |
| `--legacy-mode` | `Off` | Disable ML layout detection for the lowest RAM footprint. |
| `--page-markers` | `Off` | Insert page separator markers between pages in the Markdown output. |
| `--keep-checkpoints` | `Off` | Keep per-chunk `.md` files in `.<output_stem>_chunks/` after merging. |

Run `python cli.py --help` at any time to view all options in your terminal.

---

## Python API for LLM and RAG Pipelines

You can also call the converter directly from your own Python data ingestion, LangChain, LlamaIndex, or RAG preprocessing scripts:

```python
from pathlib import Path
from config import ConversionConfig
from converter import convert_pdf_to_markdown

config = ConversionConfig(
    pdf_path=Path("docs/handbook.pdf"),
    output_md=Path("output/handbook.md"),
    chunk_size=25,
    max_workers=4,
    extract_images=True,
    strip_headers_footers=True,
)

markdown_path = convert_pdf_to_markdown(config)
print(f"Saved Markdown to: {markdown_path}")
```

---

## How It Works

```mermaid
flowchart LR
    A["Source PDF (1 to 5,000+ Pages)"] --> B["Page Chunker (chunk_size Batches)"]
    B --> C["Parallel Worker Pool (PyMuPDF4LLM)"]
    C --> D["Atomic Checkpoints (.tmp -> .md)"]
    D --> E["1 MB Buffered Stream Merge"]
    E --> F["Clean Output (.md + _assets/)"]
```

1. **Pre-flight Validation:** Verifies the PDF exists, is not password-encrypted, and contains at least one page.
2. **Resumable Task Planning:** Slices total pages into `ChunkTask` ranges and checks `.<stem>_chunks/` so previously finished chunks are never recomputed.
3. **Isolated Worker Pool:** Uses `ProcessPoolExecutor(max_tasks_per_child=5)` so native C/ML allocations in `PyMuPDF` are periodically released back to the OS.
4. **Markdown Post-Processing:** Rejoins words hyphenated across line endings (e.g., `transfor-\nmation` -> `transformation`), collapses redundant blank lines, and converts absolute asset paths to portable relative Markdown paths.
5. **Streaming Atomic Merge:** Streams all chunk files sequentially through a `1 MB` buffer into a temporary `.md.tmp` file before atomically replacing the final `.md` output.

---

## Troubleshooting and FAQ

### Why do I get a `max_tasks_per_child` TypeError?
`ProcessPoolExecutor(..., max_tasks_per_child=...)` was added in **Python 3.11**. Upgrade to Python 3.11+ and recreate your `.venv`.

### Why is my converted `.md` file empty or missing text on scanned PDFs?
Standard PDF extraction reads embedded digital text layers. If your PDF consists of scanned page images, install Tesseract OCR on your machine and run with `--ocr` (without `--legacy-mode`).

### How do I convert a huge PDF on a low-RAM laptop?
Lower `--workers` and `--chunk-size`, and enable `--legacy-mode` to turn off ML layout detection:
```bash
python cli.py "large.pdf" -o "large.md" --legacy-mode --workers 2 --chunk-size 10
```

### What happens if conversion stops halfway through a 1,000-page PDF?
Nothing is lost. Atomic chunk checkpoints remain in `.<output_stem>_chunks/`. Run the same command again (keep the same `-o` and `--chunk-size`) and the progress bar will resume from the exact page chunk where it left off.

### Can it convert password-protected PDFs?
Encrypted PDFs raise `ValueError: PDF is password-protected`. Remove password encryption from the PDF first before running the converter.

---

## Project Structure

```text
PDF-to-.MD-Using-Python/
├── cli.py                    # Command-line interface and argument parser
├── config.py                 # Immutable ConversionConfig dataclass and path helpers
├── converter.py              # Multiprocessing chunk worker, Markdown cleaner, and stream merger
├── requirements.txt          # Runtime Python dependencies (pymupdf, pymupdf4llm, tqdm)
├── CITATION.cff              # Structured repository citation and discovery metadata
├── LICENSE                   # MIT License
└── docs/
    └── BACKLINK_STRATEGY.md  # GitHub SEO metadata and authority backlink playbook
```

---

## License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for full text.

---

## Author and Verified Links

Built and maintained by **S. M. Nabil Mushfique**.

- **Portfolio:** [nabil-portfolio-p2jg.vercel.app](https://nabil-portfolio-p2jg.vercel.app)
- **GitHub:** [@nabilmushfique460](https://github.com/nabilmushfique460)
- **LinkedIn:** [S. M. Nabil Mushfique](https://www.linkedin.com/in/s-m-nabil-mushfique-6271bb425/)
