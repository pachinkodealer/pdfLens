"""
pdfLens — PDF Extraction Pipeline
Extracts text, tables, and metadata from uploaded PDF files.
Uses pdfplumber for layout-aware extraction.
"""

import io
import pdfplumber
import pandas as pd
from pypdf import PdfReader


def extract(pdf_bytes: bytes) -> dict:
    """
    Master extraction function. Runs all extraction steps and returns
    a unified result dict with metadata, text, and tables.

    Args:
        pdf_bytes: Raw bytes of the uploaded PDF file

    Returns:
        {
            "metadata":   {...},
            "page_count": int,
            "pages":      [{"page": int, "text": str, "tables": [DataFrame]}],
            "all_tables": [DataFrame],   # flat list across all pages
            "full_text":  str,           # concatenated text from all pages
            "doc_type":   str,           # detected document type hint
        }
    """
    metadata   = extract_metadata(pdf_bytes)
    pages      = extract_pages(pdf_bytes)
    full_text  = "\n\n".join(p["text"] for p in pages if p["text"].strip())
    all_tables = [tbl for p in pages for tbl in p["tables"]]
    doc_type   = detect_doc_type(full_text, all_tables)

    print(f"[extractor] {metadata.get('page_count', 0)} pages | "
          f"{len(all_tables)} tables | doc_type: {doc_type}")

    return {
        "metadata":   metadata,
        "page_count": metadata.get("page_count", 0),
        "pages":      pages,
        "all_tables": all_tables,
        "full_text":  full_text,
        "doc_type":   doc_type,
    }


def extract_metadata(pdf_bytes: bytes) -> dict:
    """Extract document metadata using pypdf."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    meta   = reader.metadata or {}
    return {
        "title":      meta.get("/Title", ""),
        "author":     meta.get("/Author", ""),
        "subject":    meta.get("/Subject", ""),
        "creator":    meta.get("/Creator", ""),
        "page_count": len(reader.pages),
    }


def extract_pages(pdf_bytes: bytes) -> list[dict]:
    """
    Extract text and tables from each page using pdfplumber.
    Tables are returned as pandas DataFrames with cleaned headers.
    """
    results = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text   = page.extract_text() or ""
            tables = _extract_tables_from_page(page)
            results.append({"page": i, "text": text.strip(), "tables": tables})
    return results


def _extract_tables_from_page(page) -> list[pd.DataFrame]:
    """Extract and clean tables from a single pdfplumber page."""
    raw_tables = page.extract_tables()
    dfs = []
    for raw in raw_tables:
        if not raw or len(raw) < 2:
            continue
        # Use first row as header; clean None cells
        header = [str(cell).strip() if cell else f"col_{i}"
                  for i, cell in enumerate(raw[0])]
        # Deduplicate headers
        seen = {}
        clean_header = []
        for h in header:
            if h in seen:
                seen[h] += 1
                clean_header.append(f"{h}_{seen[h]}")
            else:
                seen[h] = 0
                clean_header.append(h)

        rows = [[str(cell).strip() if cell is not None else ""
                 for cell in row] for row in raw[1:]]
        df = pd.DataFrame(rows, columns=clean_header)
        # Drop entirely empty rows
        df = df[~df.apply(lambda r: r.str.strip().eq("").all(), axis=1)]
        if not df.empty:
            dfs.append(df)
    return dfs


def detect_doc_type(text: str, tables: list) -> str:
    """
    Heuristic document type detection based on keyword signals.
    Returns one of: invoice, policy, report, financial, form, table_heavy, general
    """
    text_lower = text.lower()
    has_tables = len(tables) > 0

    signals = {
        "invoice":   ["invoice", "bill to", "total due", "payment terms", "po number", "subtotal"],
        "policy":    ["policy", "compliance", "procedure", "effective date", "owning department", "regulation"],
        "financial": ["revenue", "net income", "earnings", "balance sheet", "cash flow", "fiscal year", "ebitda"],
        "report":    ["executive summary", "findings", "recommendations", "analysis", "quarterly", "annual report"],
        "form":      ["signature", "date of birth", "please complete", "applicant", "checkbox", "form number"],
    }

    scores = {doc: sum(1 for kw in kws if kw in text_lower)
              for doc, kws in signals.items()}
    best = max(scores, key=scores.get)

    if scores[best] == 0:
        return "table_heavy" if has_tables else "general"
    return best
