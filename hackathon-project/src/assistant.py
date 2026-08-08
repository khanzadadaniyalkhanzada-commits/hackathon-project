"""
assistant.py
------------
CivicAssistant: a natural-language AI assistant over the civic complaint data.

This is the optional "AI Assistant" capability from the spec (and a light,
explainable form of a RAG-style civic assistant): the user asks a question in
plain English, the assistant detects the intent, RETRIEVES the relevant data
from the existing OOP services (DatabaseManager + StatisticsService via
ComplaintManager) and GENERATES a written answer.

WHAT IT RECEIVES : a user question (string).
WHAT IT DOES     : intent detection (keyword / regex NLU) -> data retrieval.
WHAT IT RETURNS  : a natural-language answer grounded in the real database.
LIMITATIONS      : understands civic-domain questions (counts, priorities,
                   categories, status, complaint lookup). Very open-ended or
                   off-topic questions fall back to a help message.

Kept as its own class so it plugs cleanly into the OOP architecture and reuses
the same services the rest of the app uses (no duplicated logic).
"""

import re

from .analytics import StatisticsService
from .models import Department


class CivicAssistant:
    # words that map to a complaint category
    CATEGORY_SYNONYMS = {
        "Road": ["road", "pothole", "street ", "footpath"],
        "Water": ["water", "leak", "pipe", "tap", "supply"],
        "Waste": ["waste", "garbage", "trash", "rubbish", "dump", "bin"],
        "Electricity": ["electric", "power", "streetlight", "street light",
                        "light", "wire", "transformer", "voltage"],
        "Drainage": ["drain", "sewage", "sewer", "gutter"],
        "Safety": ["safety", "unsafe", "danger", "stray"],
        "Other": ["other"],
    }
    PRIORITIES = ["Critical", "High", "Medium", "Low"]
    STATUS_WORDS = {
        "Open": ["open"],
        "Assigned": ["assigned"],
        "In Progress": ["in progress", "progress", "working"],
        "Resolved": ["resolved", "closed", "fixed", "done"],
    }

    def __init__(self, manager):
        # manager is a ComplaintManager (composition, not inheritance)
        self._manager = manager

    # ------------------------------------------------------------------
    # public entry point
    # ------------------------------------------------------------------
    def ask(self, message: str) -> str:
        text = (message or "").strip().lower()
        if not text:
            return "Please ask me something about the civic complaints. Try: " \
                   "\"how many water complaints?\""

        complaints = self._manager.all_complaints()
        stats = StatisticsService(complaints)

        # 1) direct complaint lookup by ID (most specific)
        m = re.search(r"cmp-[a-z0-9]+", text)
        if m:
            return self._lookup(m.group().upper())

        # 2) greeting / help
        if self._any(text, ["hello", "hi ", "hey", "salam", "assalam",
                             "help", "what can you", "who are you"]):
            return self._help()

        # 3) empty database guard
        if not complaints:
            return "There are no complaints in the system yet. Once citizens " \
                   "start reporting problems, I can answer questions about them."

        # 4) resolution rate
        if "resolution rate" in text or ("resolve" in text and "rate" in text):
            return (f"The current resolution rate is "
                    f"{stats.resolution_rate()}% "
                    f"({self._status_count(complaints, 'Resolved')} of "
                    f"{stats.total()} complaints resolved).")

        # 5) urgent / unresolved
        if self._any(text, ["urgent", "unresolved", "pending", "not resolved",
                            "need attention", "attention"]):
            n = stats.urgent_open()
            items = [c for c in complaints
                     if c.priority in ("Critical", "High") and c.status != "Resolved"]
            return (f"There are {n} urgent (Critical/High) complaints still open.\n"
                    + self._preview(items))

        # 6) most common / top problem
        if self._any(text, ["most common", "top", "frequent", "biggest",
                            "most reported", "common problem"]):
            cat = stats.most_common_category()
            by = stats.by_category()
            return (f"The most common problem is \"{cat}\" with "
                    f"{by.get(cat, 0)} complaints.\n"
                    f"Full breakdown: " + self._dist(by))

        # 7) department question
        if self._any(text, ["who handles", "which department", "department for",
                            "responsible", "who is responsible"]):
            cat = self._detect_category(text)
            if cat:
                return f"{cat} complaints are handled by the " \
                       f"{Department.for_category(cat).name}."
            return "Departments: " + ", ".join(
                f"{c} -> {Department.for_category(c).name}"
                for c in self.CATEGORY_SYNONYMS)

        # 8) category and/or priority based count / list
        category = self._detect_category(text)
        priority = self._detect_priority(text)
        status = self._detect_status(text)

        wants_list = self._any(text, ["show", "list", "which", "what are",
                                      "give me", "display"])

        if category or priority or status:
            matched = [c for c in complaints
                       if (not category or c.category == category)
                       and (not priority or c.priority == priority)
                       and (not status or c.status == status)]
            label = " ".join(x for x in [priority, category, status] if x) or "matching"
            if wants_list:
                return (f"Found {len(matched)} {label} complaint(s):\n"
                        + self._preview(matched))
            return f"There are {len(matched)} {label} complaint(s)."

        # 9) plain total
        if self._any(text, ["how many", "total", "number of", "count"]):
            return (f"There are {stats.total()} complaints in total.\n"
                    f"By priority: " + self._dist(stats.by_priority()))

        # 10) fallback
        return self._help(fallback=True)

    # ------------------------------------------------------------------
    # handlers / helpers
    # ------------------------------------------------------------------
    def _lookup(self, complaint_id: str) -> str:
        c = self._manager.get_complaint(complaint_id)
        if not c:
            return f"I couldn't find a complaint with ID {complaint_id}."
        return (f"Complaint {c.id}\n"
                f"- Category: {c.category}\n"
                f"- Priority: {c.priority}\n"
                f"- Status: {c.status}\n"
                f"- Department: {c.assigned_department}\n"
                f"- Location: {c.location}\n"
                f"- Reported: {c.date}\n"
                f"- Summary: {c.summary}")

    @staticmethod
    def _status_count(complaints, status):
        return sum(1 for c in complaints if c.status == status)

    def _detect_category(self, text):
        for cat, syns in self.CATEGORY_SYNONYMS.items():
            if cat == "Other":
                continue
            if any(s in text for s in syns):
                return cat
        return None

    def _detect_priority(self, text):
        for p in self.PRIORITIES:
            if p.lower() in text:
                return p
        return None

    def _detect_status(self, text):
        for status, words in self.STATUS_WORDS.items():
            if any(w in text for w in words):
                return status
        return None

    @staticmethod
    def _any(text, keywords):
        return any(k in text for k in keywords)

    @staticmethod
    def _dist(d: dict) -> str:
        return ", ".join(f"{k}: {v}" for k, v in d.items() if v)

    @staticmethod
    def _preview(items, limit=5) -> str:
        if not items:
            return "(none)"
        lines = [f"  • {c.id} [{c.priority}] {c.category} - {c.location}"
                 for c in items[:limit]]
        if len(items) > limit:
            lines.append(f"  ...and {len(items) - limit} more.")
        return "\n".join(lines)

    def _help(self, fallback=False) -> str:
        intro = ("I didn't quite get that. " if fallback else
                 "Hi! I'm the Civic Assistant. ")
        return (intro + "I can answer questions about the civic complaints, e.g.:\n"
                "  • How many water complaints are there?\n"
                "  • Show me all critical complaints\n"
                "  • What is the most common problem?\n"
                "  • How many are still unresolved?\n"
                "  • Who handles drainage issues?\n"
                "  • Status of CMP-XXXXXXXX")
