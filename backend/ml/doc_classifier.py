"""
pdfLens — Document Type Classifier
Classifies PDF documents by type using TF-IDF + RandomForest.
Self-training on seed corpus — no separate training script needed.
Types: invoice, policy, financial, report, form, general
"""

import os
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

MODEL_PATH  = "backend/ml/doc_classifier.pkl"
ENCODER_PATH = "backend/ml/doc_encoder.pkl"

_SEED_CORPUS = [
    ("invoice bill payment due total amount vendor purchase order subtotal tax remittance", "invoice"),
    ("invoice number date billed to ship to quantity unit price line item payment terms net 30", "invoice"),
    ("receipt transaction amount paid customer order confirmation", "invoice"),
    ("policy procedure compliance regulation effective date owning department approved by", "policy"),
    ("this policy establishes requirements employees must comply with regulatory obligations", "policy"),
    ("standard operating procedure SOP workflow step approval authority", "policy"),
    ("revenue net income operating expenses EBITDA balance sheet cash flow fiscal quarter", "financial"),
    ("earnings per share gross margin profit loss income statement financial results", "financial"),
    ("annual report shareholder equity debt liabilities assets financial statements audited", "financial"),
    ("executive summary findings recommendations analysis conclusion strategic objectives", "report"),
    ("market analysis competitive landscape performance metrics KPI dashboard quarterly review", "report"),
    ("research report survey results methodology sample size data analysis key insights", "report"),
    ("applicant name date of birth signature please complete section checkbox required field", "form"),
    ("application form employee information department start date approved by HR", "form"),
    ("please print clearly complete all fields submit by deadline attach supporting documents", "form"),
    ("general document overview introduction background information context purpose scope", "general"),
    ("meeting notes agenda action items follow up discussed agreed next steps", "general"),
]

_model: Pipeline | None = None
_label_encoder: LabelEncoder | None = None


def _load_or_train():
    global _model, _label_encoder

    if os.path.exists(MODEL_PATH) and os.path.exists(ENCODER_PATH):
        _model = joblib.load(MODEL_PATH)
        _label_encoder = joblib.load(ENCODER_PATH)
        print("[doc_classifier] Loaded pre-trained model.")
        return

    print("[doc_classifier] Training on seed corpus...")
    texts  = [t for t, _ in _SEED_CORPUS]
    labels = [l for _, l in _SEED_CORPUS]

    _label_encoder = LabelEncoder()
    y = _label_encoder.fit_transform(labels)

    _model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=300, stop_words="english")),
        ("clf",   RandomForestClassifier(n_estimators=100, random_state=42)),
    ])
    _model.fit(texts, y)

    joblib.dump(_model, MODEL_PATH)
    joblib.dump(_label_encoder, ENCODER_PATH)
    print(f"[doc_classifier] Model saved.")


def classify(text: str) -> tuple[str, float]:
    """
    Classify a document by its extracted text.

    Returns:
        (doc_type: str, confidence: float)
    """
    if _model is None:
        _load_or_train()

    trimmed = text[:2000] if len(text) > 2000 else text
    encoded = _model.predict([trimmed])
    proba   = _model.predict_proba([trimmed]).max()
    label   = _label_encoder.inverse_transform(encoded)[0]
    return label, round(float(proba), 2)
