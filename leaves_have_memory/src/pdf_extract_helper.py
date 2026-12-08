"""Multi-format text extraction helper for PDFs, DOCX, and Apple Pages.

- `.docx` and `.pages` work out of the box with zero external dependencies (Python stdlib).
- `.pdf` uses `pymupdf` (`fitz`) or `pypdf` when run in the `mystic_codex` conda environment,
  and flags image-only / scanned PDFs (such as Popoola's `101 Medicinas de Ifa`) for OCR
  via `../tools/ocr_pdf.py`.

Usage:
    python src/pdf_extract_helper.py "<path_to_file>" --out staged_pages.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ingest_corpus import extract_docx_paragraphs, extract_pages_strings, nfc, sha256_file


def extract_document(path: Path) -> dict:
    ext = path.suffix.lower()
    result = {
        "file_name": nfc(path.name),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
        "format": ext.lstrip("."),
        "needs_ocr": False,
        "pages": [],
    }
    if ext == ".docx":
        paras = extract_docx_paragraphs(path)
        result["pages"] = [{"page_number": i + 1, "unit": "paragraph", "text": p} for i, p in enumerate(paras)]
        return result
    if ext == ".pages":
        strings = extract_pages_strings(path)
        result["pages"] = [{"page_number": 1, "unit": "iwa_strings", "text": "\n".join(strings)}]
        return result
    if ext == ".pdf":
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(path))
            non_empty = 0
            for idx, page in enumerate(doc, start=1):
                txt = nfc(page.get_text("text").strip())
                if txt:
                    non_empty += 1
                result["pages"].append({"page_number": idx, "unit": "pdf_page", "text": txt})
            if len(doc) > 0 and (non_empty / len(doc)) < 0.2:
                result["needs_ocr"] = True
            return result
        except ImportError:
            pass

        try:
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(str(path))
            non_empty = 0
            for idx, page in enumerate(reader.pages, start=1):
                txt = nfc((page.extract_text() or "").strip())
                if txt:
                    non_empty += 1
                result["pages"].append({"page_number": idx, "unit": "pdf_page", "text": txt})
            if len(reader.pages) > 0 and (non_empty / len(reader.pages)) < 0.2:
                result["needs_ocr"] = True
            return result
        except ImportError as exc:
            raise RuntimeError(
                "PDF extraction requires `pymupdf` or `pypdf` (run in `conda activate mystic_codex`). "
                "Note: `.docx` and `.pages` extraction work with Python stdlib alone."
            ) from exc

    raise ValueError(f"Unsupported file extension: {ext}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract page-anchored text for Leaves Have Memory ingestion.")
    parser.add_argument("input_path", type=Path)
    parser.add_argument("--out", type=Path, help="Optional output JSON path.")
    args = parser.parse_args()
    doc = extract_document(args.input_path)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Extracted {len(doc['pages'])} units (needs_ocr={doc['needs_ocr']}) -> {args.out}")
    else:
        print(json.dumps({"file_name": doc["file_name"], "pages": len(doc["pages"]), "needs_ocr": doc["needs_ocr"]}, indent=2))


if __name__ == "__main__":
    main()
