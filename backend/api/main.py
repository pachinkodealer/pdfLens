"""
pdfLens — FastAPI Backend
Upload a PDF → extract text/tables → classify → structure → export as CSV.
"""

import io
import os
import uuid
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend.pipeline.pdf_extractor import extract
from backend.pipeline.structurer import structure_with_llm, tables_to_dataframe
from backend.ml.doc_classifier import classify
from backend.llm.query_engine import ask

app = FastAPI(
    title="pdfLens API",
    description="Upload PDFs → extract, classify, and export structured CSV data.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store: job_id → {result, df}
_jobs: dict[str, dict] = {}


@app.get("/")
def health():
    return {"status": "ok", "message": "pdfLens API is live"}


@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file. Extracts text and tables, classifies the document type,
    and structures the content into a DataFrame ready for CSV export.

    Returns a job_id to use for /preview, /export-csv, and /query.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()

    # Step 1: Extract
    extracted = extract(pdf_bytes)

    # Step 2: Classify
    doc_type, confidence = classify(extracted["full_text"])

    # Step 3: Structure into DataFrame
    if extracted["all_tables"]:
        df = tables_to_dataframe(extracted["all_tables"])
        source = "tables"
    else:
        df = structure_with_llm(extracted["full_text"], doc_type)
        source = "llm"

    # Store result
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "filename":   file.filename,
        "metadata":   extracted["metadata"],
        "page_count": extracted["page_count"],
        "doc_type":   doc_type,
        "confidence": confidence,
        "source":     source,
        "df":         df,
        "full_text":  extracted["full_text"],
    }

    return {
        "job_id":     job_id,
        "filename":   file.filename,
        "page_count": extracted["page_count"],
        "doc_type":   doc_type,
        "confidence": confidence,
        "source":     source,
        "rows":       len(df),
        "columns":    list(df.columns),
        "metadata":   extracted["metadata"],
    }


@app.get("/preview/{job_id}")
def preview(job_id: str, rows: int = 20):
    """Returns the first N rows of the structured data as JSON."""
    job = _get_job(job_id)
    df  = job["df"]
    return {
        "job_id":  job_id,
        "rows":    len(df),
        "columns": list(df.columns),
        "data":    df.head(rows).to_dict(orient="records"),
    }


@app.get("/export-csv/{job_id}")
def export_csv(job_id: str):
    """Stream the full structured DataFrame as a downloadable CSV file."""
    job = _get_job(job_id)
    df  = job["df"]

    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)

    filename = job["filename"].replace(".pdf", ".csv")

    # Save a copy to the exports directory
    export_path = f"exports/{filename}"
    df.to_csv(export_path, index=False)
    print(f"[export] Saved to {export_path}")

    return StreamingResponse(
        iter([csv_buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/query/{job_id}")
def query(job_id: str, question: str):
    """Ask a natural language question about the extracted data."""
    job = _get_job(job_id)
    if job["df"].empty:
        raise HTTPException(status_code=400, detail="No data extracted yet.")

    data   = job["df"].to_dict(orient="records")
    answer = ask(question=question, data=data)
    return {"question": question, "answer": answer}


@app.get("/jobs")
def list_jobs():
    """List all processed PDFs in this session."""
    return [
        {
            "job_id":     jid,
            "filename":   j["filename"],
            "doc_type":   j["doc_type"],
            "rows":       len(j["df"]),
            "columns":    len(j["df"].columns),
        }
        for jid, j in _jobs.items()
    ]


def _get_job(job_id: str) -> dict:
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found. Upload a PDF first.")
    return _jobs[job_id]
