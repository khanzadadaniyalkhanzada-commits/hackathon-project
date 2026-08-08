"""
ai_analyzer.py
--------------
The mandatory AI component, wrapped in a single OOP class: AIAnalyzer.

WHAT THE AI RECEIVES : raw citizen complaint text (a string).
WHAT THE AI DOES     : two trained scikit-learn models
                         1) TF-IDF + LogisticRegression -> Category
                         2) TF-IDF + LogisticRegression -> Priority
                       plus a rule-assisted extractive Summary generator.
WHAT THE AI RETURNS  : { category, priority, summary, confidence, department }
LIMITATIONS          : trained on a small synthetic dataset, so it recognises
                       common civic vocabulary; unusual phrasing or non-civic
                       text may be misclassified. It reports a confidence score
                       so low-confidence predictions can be flagged.

This class is deliberately self-contained (no external API / no API key) so the
deployed demo always works offline and is fully reproducible.
"""

import os
import pickle
import re

from .models import Department

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
CATEGORY_MODEL_PATH = os.path.join(MODEL_DIR, "category_model.pkl")
PRIORITY_MODEL_PATH = os.path.join(MODEL_DIR, "priority_model.pkl")


class AIAnalyzer:
    """
    Loads the trained ML pipelines once and exposes a single analyze() method
    that the ComplaintManager calls for every new complaint.
    """

    # priority keywords used only to *nudge* / explain the summary,
    # the actual priority still comes from the ML model.
    _URGENT_HINTS = [
        "emergency", "urgent", "danger", "life", "electrocut", "fatal",
        "immediately", "critical", "accident", "children", "burst",
    ]

    def __init__(self):
        self._category_model = self._load(CATEGORY_MODEL_PATH)
        self._priority_model = self._load(PRIORITY_MODEL_PATH)
        self._ready = self._category_model is not None and self._priority_model is not None

    @staticmethod
    def _load(path):
        """Load a pickled sklearn pipeline; return None if not yet trained."""
        if os.path.exists(path):
            with open(path, "rb") as f:
                return pickle.load(f)
        return None

    @property
    def is_ready(self) -> bool:
        return self._ready

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def analyze(self, text: str) -> dict:
        """
        Turn an unstructured complaint into structured, actionable data.
        Returns a dict consumed by Complaint.apply_ai_result().
        """
        text = (text or "").strip()
        if not text:
            return {
                "category": "Other",
                "priority": "Low",
                "summary": "Empty complaint received.",
                "confidence": 0.0,
                "department": Department.for_category("Other").name,
            }

        if not self._ready:
            # Graceful fallback so the app never crashes if the model file
            # is missing. Uses a simple keyword rule instead.
            return self._fallback(text)

        category, cat_conf = self._predict(self._category_model, text)
        priority, pri_conf = self._predict(self._priority_model, text)
        confidence = round((cat_conf + pri_conf) / 2, 2)

        return {
            "category": category,
            "priority": priority,
            "summary": self._make_summary(text, category, priority),
            "confidence": confidence,
            "department": Department.for_category(category).name,
        }

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    @staticmethod
    def _predict(model, text):
        """Run a pipeline and return (label, probability_of_that_label)."""
        label = model.predict([text])[0]
        confidence = 0.0
        if hasattr(model, "predict_proba"):
            proba = model.predict_proba([text])[0]
            confidence = float(max(proba))
        return label, confidence

    def _make_summary(self, text: str, category: str, priority: str) -> str:
        """
        Generate a short, actionable summary for the service team.
        Extractive + template based: picks the most informative sentence and
        frames it as an operational instruction.
        """
        # first meaningful sentence as the core fact
        sentences = re.split(r"[.;\n]", text)
        core = ""
        for s in sentences:
            s = s.strip()
            if len(s) > 12:
                core = s
                break
        core = core or text[:80]

        urgent = any(h in text.lower() for h in self._URGENT_HINTS)
        action = "Dispatch a team immediately" if priority in ("Critical", "High") or urgent \
            else "Schedule an inspection"

        dept = Department.for_category(category).name
        return f"{action}. {category} issue reported: \"{core}\". Route to {dept}."

    def _fallback(self, text: str) -> dict:
        """Keyword-rule fallback if models are not trained yet."""
        t = text.lower()
        rules = {
            "Water": ["water", "leak", "pipe", "tap", "supply"],
            "Road": ["road", "pothole", "street ", "manhole", "crack"],
            "Waste": ["garbage", "trash", "waste", "rubbish", "dump"],
            "Electricity": ["light", "power", "electric", "wire", "transformer"],
            "Drainage": ["drain", "sewage", "gutter", "sewer"],
            "Safety": ["unsafe", "danger", "safety", "stray", "harass"],
        }
        category = "Other"
        for cat, kws in rules.items():
            if any(k in t for k in kws):
                category = cat
                break
        priority = "Critical" if any(h in t for h in self._URGENT_HINTS) else "Medium"
        return {
            "category": category,
            "priority": priority,
            "summary": self._make_summary(text, category, priority),
            "confidence": 0.4,
            "department": Department.for_category(category).name,
        }

    def explain(self) -> dict:
        """Self-describing metadata for the README / demo Q&A."""
        return {
            "input": "Raw complaint text (string).",
            "models": "Two TF-IDF + LogisticRegression pipelines (category, priority).",
            "output": "category, priority, actionable summary, department, confidence.",
            "limitations": "Trained on a small synthetic civic dataset; unusual "
                           "or non-civic text may be misclassified.",
        }
