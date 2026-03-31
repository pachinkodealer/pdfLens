# pdfLens — PDF to CSV Converter

> Upload any PDF → extract text and tables → classify document type → structure with LLM → export as CSV.

## Stack

| Layer | Technology |
|---|---|
| PDF Extraction | pdfplumber, pypdf |
| Doc Classification | scikit-learn TF-IDF + RandomForest |
| LLM Structuring | LangChain + OpenAI GPT |
| API | FastAPI |
| Frontend | Streamlit |

## Setup

```bash
cd pdfLens
python -m venv venv
venv\Scripts\activate

pip install --prefer-binary -r requirements.txt

cp .env.example .env
# Add your OPENAI_API_KEY to .env
```

## Run

```bash
# Terminal 1 — API
py -m uvicorn backend.api.main:app --reload

# Terminal 2 — Frontend
py -m streamlit run frontend/app.py
```

## How It Works

1. **Upload** — Send a PDF to `/upload-pdf`
2. **Extract** — pdfplumber pulls text and tables from every page
3. **Classify** — TF-IDF + RandomForest identifies the document type (invoice, policy, financial, report, form)
4. **Structure** — If tables exist, they're merged into a DataFrame. If not, the LLM reads the raw text and returns structured JSON
5. **Export** — Download the result as a CSV or query it in natural language
