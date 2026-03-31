"""
pdfLens — LLM Query Engine
Lets users ask natural language questions about the extracted CSV data.
Same pattern as DataLens query_engine.py.
"""

import os
import pandas as pd
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = "gpt-3.5-turbo"


def build_summary(data: list[dict]) -> str:
    df = pd.DataFrame(data)
    lines = [
        f"Total rows: {len(df)}",
        f"Columns: {', '.join(df.columns.tolist())}",
    ]
    sample = df.head(5).to_csv(index=False)
    lines.append(f"\nSample rows:\n{sample}")
    return "\n".join(lines)


def ask(question: str, data: list[dict]) -> str:
    summary = build_summary(data)

    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a helpful data analyst. Answer questions about the following "
            "dataset extracted from a PDF document. Be accurate and concise.\n\n"
            "Dataset summary:\n{summary}"
        )),
        ("human", "{question}"),
    ])

    llm   = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0)
    chain = prompt | llm | StrOutputParser()
    return chain.invoke({"summary": summary, "question": question})
