"""
pdfLens — LLM Structurer
When a PDF has no clean tables, uses an LLM to read the raw text
and structure it into rows and columns suitable for CSV export.
"""

import json
import pandas as pd
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import os

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = "gpt-3.5-turbo"

STRUCTURE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a data extraction expert. Your job is to read text extracted from a PDF "
        "and convert it into a structured table in JSON format.\n\n"
        "Rules:\n"
        "- Identify the most meaningful columns for the data (5-10 columns max)\n"
        "- Return ONLY a valid JSON object with two keys:\n"
        "  'columns': list of column name strings\n"
        "  'rows': list of lists (each inner list is one row, values matching columns order)\n"
        "- If the text is not tabular, extract key-value pairs as a two-column table: 'Field', 'Value'\n"
        "- Do not include any explanation, markdown, or code fences — raw JSON only\n\n"
        "Document type hint: {doc_type}"
    )),
    ("human", "Extract structured data from this PDF text:\n\n{text}"),
])


def structure_with_llm(text: str, doc_type: str = "general") -> pd.DataFrame:
    """
    Uses an LLM to convert unstructured PDF text into a DataFrame.
    Falls back to a single-column DataFrame if parsing fails.

    Args:
        text:     Raw text extracted from the PDF
        doc_type: Document type hint to guide the LLM

    Returns:
        pandas DataFrame
    """
    # Trim to ~3000 chars to stay within token limits
    trimmed = text[:3000] if len(text) > 3000 else text

    llm   = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0)
    chain = STRUCTURE_PROMPT | llm | StrOutputParser()

    try:
        raw_json = chain.invoke({"text": trimmed, "doc_type": doc_type})
        raw_json = raw_json.strip().strip("```json").strip("```").strip()
        data = json.loads(raw_json)
        columns = data.get("columns", [])
        rows    = data.get("rows", [])
        df = pd.DataFrame(rows, columns=columns)
        print(f"[structurer] LLM extracted {len(df)} rows x {len(df.columns)} columns.")
        return df
    except Exception as e:
        print(f"[structurer] LLM structuring failed: {e}. Falling back to raw text.")
        return pd.DataFrame({"extracted_text": [line.strip()
                             for line in text.split("\n") if line.strip()]})


def tables_to_dataframe(tables: list) -> pd.DataFrame:
    """
    Merge multiple extracted table DataFrames into one.
    Aligns columns where possible; fills gaps with empty strings.
    """
    if not tables:
        return pd.DataFrame()
    if len(tables) == 1:
        return tables[0]

    merged = pd.concat(tables, ignore_index=True)
    merged = merged.fillna("")
    print(f"[structurer] Merged {len(tables)} tables → {len(merged)} rows.")
    return merged
