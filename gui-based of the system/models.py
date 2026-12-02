"""models.py - Item classes and validation (encapsulation, inheritance, polymorphism)."""
from abc import ABC, abstractmethod
from datetime import date, datetime

VALID_STATUSES = ("Lost", "Found", "Claimed")
VALID_TYPES = ("Lost", "Found")


class ValidationError(ValueError):
    """Raised when data breaks a business rule."""


def normalize_status(value):
    """Return the canonical status ('claimed' -> 'Claimed') or raise ValidationError."""
    text = str(value).strip().title()
    if text not in VALID_STATUSES:
        raise ValidationError(
            f"Invalid item status: '{value}'. Use one of {', '.join(VALID_STATUSES)}")
    return text


class Item(ABC):
    """Abstract base class holding the data shared by every report."""

    item_type = None       # set by subclasses
    default_status = None  # set by subclasses

    def __init__(self, item_id, name, description="", location="",
                 date_reported=None, status=None):
        # Every assignment goes through a property setter, so validation always runs.
        self.item_id = item_id
        self.name = name
        self.description = description
        self.location = location
        self.date_reported = date_reported or date.today().isoformat()
        self.status = status or self.default_status

    # ---- item_id ----
    @property
    def item_id(self):
        return self._item_id

    @item_id.setter
    def item_id(self, value):
        value = str(value).strip()
        if not value:
            raise ValidationError("Item ID is required")
        self._item_id = value

    # ---- name ----
    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not value:
            raise ValidationError("Item name is required")
        self._name = value

    # ---- description ----
    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = str(value or "").strip()

    # ---- location ----
    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, value):
        self._location = str(value or "").strip()

    # ---- date_reported ----
    @property
    def date_reported(self):
        return self._date_reported

    @date_reported.setter
    def date_reported(self, value):
        value = str(value).strip()
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            raise ValidationError(
                f"Invalid date '{value}'. Use the format YYYY-MM-DD")
        self._date_reported = value

    # ---- status ----
    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = normalize_status(value)

    def to_row(self):
        """Values in the same order as the columns of the items table."""
        return (self.item_id, self.name, self.description, self.location,
                self.date_reported, self.status, self.item_type)

    @abstractmethod
    def summary(self):
        """One-line text describing the report."""

    @abstractmethod
    def next_action(self):
        """What staff should do next."""

    def __repr__(self):
        return f"{type(self).__name__}({self.item_id!r}, {self.name!r}, {self.status!r})"


class LostItem(Item):
    """An item that its owner has reported as missing."""

    item_type = "Lost"
    default_status = "Lost"

    def summary(self):
        return (f"[LOST] {self.name} - last seen at "
                f"{self.location or 'unknown location'} on {self.date_reported}")

    def next_action(self):
        if self.status == "Claimed":
            return "Nothing to do: the owner has the item back."
        return "Check the found-items list for a match."


class FoundItem(Item):
    """An item that someone has handed in."""

    item_type = "Found"
    default_status = "Found"

    def summary(self):
        return (f"[FOUND] {self.name} - found at "
                f"{self.location or 'unknown location'} on {self.date_reported}")

    def next_action(self):
        if self.status == "Claimed":
            return "Nothing to do: the item was returned."
        return "Keep it safe and contact the possible owner."


ITEM_CLASSES = {"Lost": LostItem, "Found": FoundItem}


def create_item(item_type, item_id, name, description="", location="",
                date_reported=None, status=None):
    """Factory: pick the right subclass for item_type."""
    key = str(item_type).strip().title()
    if key not in ITEM_CLASSES:
        raise ValidationError(f"Invalid report type: '{item_type}'. Use Lost or Found")
    return ITEM_CLASSES[key](item_id, name, description, location,
                             date_reported, status)
