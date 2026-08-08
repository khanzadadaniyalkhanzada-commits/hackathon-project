"""
models.py
---------
Core domain entities for the AI Smart Civic Services platform.

Batch-5 (OOP) focus: these classes demonstrate constructors, encapsulation
(private attributes + properties), methods, and inheritance.

Class hierarchy:
    Person (base)
      |-- Citizen        : the user who submits a complaint
    Department           : a service team that resolves complaints
    Complaint            : the central entity that flows through the system
"""

from datetime import datetime
import uuid


class Person:
    """Base class for anyone in the system (demonstrates inheritance)."""

    def __init__(self, name: str, contact: str):
        self._name = name.strip() if name else "Anonymous"
        self._contact = contact.strip() if contact else "N/A"

    # --- Encapsulation via read-only properties ---
    @property
    def name(self) -> str:
        return self._name

    @property
    def contact(self) -> str:
        return self._contact

    def role(self) -> str:
        """Overridden by subclasses."""
        return "person"


class Citizen(Person):
    """A citizen who reports civic problems."""

    def __init__(self, name: str = "Anonymous", contact: str = "N/A"):
        super().__init__(name, contact)

    def role(self) -> str:
        return "citizen"

    def __repr__(self):
        return f"Citizen(name={self._name!r})"


class Department:
    """
    A civic service department responsible for a category of complaints.
    Encapsulates the mapping between complaint categories and the team
    that should handle them.
    """

    # category -> department name (single source of truth)
    CATEGORY_MAP = {
        "Road": "Public Works Department",
        "Water": "Water & Sanitation Department",
        "Waste": "Solid Waste Management",
        "Electricity": "Electricity Department",
        "Drainage": "Drainage & Sewerage Department",
        "Safety": "Public Safety Department",
        "Other": "General Services Department",
    }

    def __init__(self, category: str):
        self._category = category
        self._name = self.CATEGORY_MAP.get(category, "General Services Department")

    @property
    def name(self) -> str:
        return self._name

    @property
    def category(self) -> str:
        return self._category

    @classmethod
    def for_category(cls, category: str) -> "Department":
        """Factory method: build the right department for a category."""
        return cls(category)

    def __repr__(self):
        return f"Department({self._name!r})"


class Complaint:
    """
    The central entity. A complaint flows:
        created -> analyzed by AI -> stored -> managed by admin.

    Encapsulation: internal fields are "protected" (single underscore) and
    exposed through properties / methods so state changes stay controlled.
    """

    VALID_STATUSES = ["Open", "Assigned", "In Progress", "Resolved"]

    def __init__(
        self,
        description: str,
        location: str = "Unknown",
        citizen: Citizen = None,
        complaint_id: str = None,
        date: str = None,
    ):
        self._id = complaint_id or f"CMP-{uuid.uuid4().hex[:8].upper()}"
        self._description = description.strip()
        self._location = location.strip() if location else "Unknown"
        self._citizen = citizen or Citizen()
        self._date = date or datetime.now().strftime("%Y-%m-%d %H:%M")
        self._image = None   # optional uploaded photo (path relative to /static)

        # AI-generated fields (filled in by AIAnalyzer) -----------------
        self._category = "Unclassified"
        self._priority = "Medium"
        self._summary = ""
        self._assigned_department = "Unassigned"
        self._confidence = 0.0

        # Workflow field ------------------------------------------------
        self._status = "Open"

    # ---------------- Read-only identity / content ----------------
    @property
    def id(self) -> str:
        return self._id

    @property
    def description(self) -> str:
        return self._description

    @property
    def location(self) -> str:
        return self._location

    @property
    def date(self) -> str:
        return self._date

    @property
    def citizen(self) -> Citizen:
        return self._citizen

    @property
    def image(self):
        return self._image

    def set_image(self, path: str):
        """Attach an uploaded photo (path relative to the static/ folder)."""
        self._image = path

    # ---------------- AI-controlled fields ----------------
    @property
    def category(self) -> str:
        return self._category

    @property
    def priority(self) -> str:
        return self._priority

    @property
    def summary(self) -> str:
        return self._summary

    @property
    def assigned_department(self) -> str:
        return self._assigned_department

    @property
    def confidence(self) -> float:
        return self._confidence

    def apply_ai_result(self, ai_result: dict):
        """
        Controlled mutation: only the AIAnalyzer's structured output can set
        the AI fields. Keeps the AI wiring in one place (encapsulation).
        """
        self._category = ai_result.get("category", self._category)
        self._priority = ai_result.get("priority", self._priority)
        self._summary = ai_result.get("summary", self._summary)
        self._confidence = round(float(ai_result.get("confidence", 0.0)), 2)
        self._assigned_department = Department.for_category(self._category).name

    # ---------------- Workflow ----------------
    @property
    def status(self) -> str:
        return self._status

    def update_status(self, new_status: str) -> bool:
        """Guarded status transition with validation."""
        if new_status in self.VALID_STATUSES:
            self._status = new_status
            return True
        return False

    # ---------------- Serialization ----------------
    def to_dict(self) -> dict:
        """Flatten to a plain dict for the DB layer and the JSON API."""
        return {
            "id": self._id,
            "description": self._description,
            "location": self._location,
            "citizen_name": self._citizen.name,
            "citizen_contact": self._citizen.contact,
            "date": self._date,
            "category": self._category,
            "priority": self._priority,
            "summary": self._summary,
            "assigned_department": self._assigned_department,
            "confidence": self._confidence,
            "status": self._status,
            "image": self._image,
        }

    @classmethod
    def from_dict(cls, row: dict) -> "Complaint":
        """Rebuild a Complaint object from a stored DB row."""
        citizen = Citizen(row.get("citizen_name", "Anonymous"),
                          row.get("citizen_contact", "N/A"))
        c = cls(
            description=row["description"],
            location=row.get("location", "Unknown"),
            citizen=citizen,
            complaint_id=row["id"],
            date=row.get("date"),
        )
        c._category = row.get("category", "Unclassified")
        c._priority = row.get("priority", "Medium")
        c._summary = row.get("summary", "")
        c._assigned_department = row.get("assigned_department", "Unassigned")
        c._confidence = row.get("confidence", 0.0)
        c._status = row.get("status", "Open")
        c._image = row.get("image")
        return c

    def __repr__(self):
        return (f"Complaint(id={self._id}, category={self._category}, "
                f"priority={self._priority}, status={self._status})")
