"""
pdfLens — Streamlit Frontend
Upload PDFs → extract and structure data → preview → download CSV.
"""

import requests
import pandas as pd
import streamlit as st

API_BASE_URL = "http://localhost:8000"

st.set_page_config(page_title="pdfLens", page_icon="📄", layout="wide")

st.title("pdfLens")
st.caption("PDF → Structured CSV | Extract, classify, and export data from any PDF")
st.divider()

# Session state for job tracking
if "jobs" not in st.session_state:
    st.session_state.jobs = {}
if "active_job" not in st.session_state:
    st.session_state.active_job = None

col_left, col_right = st.columns([1, 2])

# ===========================================================================
# LEFT PANEL — Upload + Job History
# ===========================================================================
with col_left:
    st.subheader("Upload PDF")
    uploaded = st.file_uploader("Choose a PDF file", type=["pdf"])

    if uploaded is not None:
        if st.button("Extract & Structure", type="primary", use_container_width=True):
            with st.spinner(f"Processing {uploaded.name}..."):
                response = requests.post(
                    f"{API_BASE_URL}/upload-pdf",
                    files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")},
                )
            if response.status_code == 200:
                result = response.json()
                job_id = result["job_id"]
                st.session_state.jobs[job_id] = result
                st.session_state.active_job = job_id
                st.success(f"Done — {result['rows']} rows extracted.")
            else:
                st.error(f"Failed: {response.json().get('detail', response.text)}")

    st.divider()

    # Job history
    if st.session_state.jobs:
        st.subheader("Processed Files")
        for jid, job in st.session_state.jobs.items():
            is_active = jid == st.session_state.active_job
            label = f"{'▶ ' if is_active else ''}{job['filename']}"
            if st.button(label, key=f"job_{jid}", use_container_width=True):
                st.session_state.active_job = jid

# ===========================================================================
# RIGHT PANEL — Results
# ===========================================================================
with col_right:
    active_id = st.session_state.active_job

    if active_id is None:
        st.info("Upload a PDF on the left to get started.")
    else:
        job = st.session_state.jobs.get(active_id, {})

        # -----------------------------------------------------------------------
        # Document metadata banner
        # -----------------------------------------------------------------------
        meta_cols = st.columns(4)
        meta_cols[0].metric("Document Type", job.get("doc_type", "—").title())
        meta_cols[1].metric("Confidence",    f"{int(job.get('confidence', 0) * 100)}%")
        meta_cols[2].metric("Pages",         job.get("page_count", "—"))
        meta_cols[3].metric("Rows Extracted", job.get("rows", "—"))

        st.caption(
            f"Source: {'Table extraction' if job.get('source') == 'tables' else 'LLM structuring'}  |  "
            f"Columns: {', '.join(job.get('columns', []))}"
        )

        st.divider()

        # -----------------------------------------------------------------------
        # Data preview
        # -----------------------------------------------------------------------
        st.subheader("Extracted Data Preview")

        preview_response = requests.get(f"{API_BASE_URL}/preview/{active_id}")
        if preview_response.status_code == 200:
            preview_data = preview_response.json()
            df_preview   = pd.DataFrame(preview_data["data"])

            if not df_preview.empty:
                st.dataframe(df_preview, use_container_width=True)
                st.caption(f"Showing first {len(df_preview)} of {preview_data['rows']} total rows.")
            else:
                st.warning("No structured data could be extracted from this PDF.")
        else:
            st.error("Could not load preview.")

        st.divider()

        # -----------------------------------------------------------------------
        # Export
        # -----------------------------------------------------------------------
        st.subheader("Export as CSV")
        export_url = f"{API_BASE_URL}/export-csv/{active_id}"

        export_response = requests.get(export_url)
        if export_response.status_code == 200:
            filename = job["filename"].replace(".pdf", ".csv")
            st.download_button(
                label="Download CSV",
                data=export_response.content,
                file_name=filename,
                mime="text/csv",
                type="primary",
                use_container_width=True,
            )
        else:
            st.error("Export failed.")

        st.divider()

        # -----------------------------------------------------------------------
        # Natural language query
        # -----------------------------------------------------------------------
        st.subheader("Ask About Your Data")
        st.caption('e.g. "What is the total amount?" or "How many rows are from 2024?"')

        question = st.text_input("Your question", key=f"q_{active_id}",
                                  placeholder="Ask anything about the extracted data...")

        if st.button("Ask", key=f"ask_{active_id}") and question:
            with st.spinner("Thinking..."):
                q_response = requests.post(
                    f"{API_BASE_URL}/query/{active_id}",
                    params={"question": question},
                )
            if q_response.status_code == 200:
                st.success(q_response.json().get("answer", "No answer returned."))
            else:
                st.error(f"Query failed: {q_response.json().get('detail', q_response.text)}")
