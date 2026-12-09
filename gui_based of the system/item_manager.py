"""item_manager.py - business logic between the GUI and the database."""
from datetime import date

from database import ItemNotFoundError
from models import ValidationError, create_item, normalize_status

# Which status may follow which. Claimed is final.
ALLOWED = {"Lost": ("Found", "Claimed"), "Found": ("Claimed",), "Claimed": ()}


class ItemManager:
    def __init__(self, repository):
        self._repo = repository

    def add_item(self, item_type, item_id, name, description="", location="",
                 date_reported=None):
        """Build and validate the object first, then store it. Returns the Item."""
        if not str(item_id).strip():
            item_id = self.next_id(item_type)
        item = create_item(item_type, item_id, name, description, location,
                           date_reported)
        if item.date_reported > date.today().isoformat():
            raise ValidationError("Date reported cannot be in the future")
        self._repo.add(item)
        return item

    def list_items(self):
        return self._repo.get_all()

    def search_items(self, keyword):
        return self._repo.search(keyword)

    def next_id(self, item_type):
        """L001, L002... for lost reports; F001... for found reports."""
        prefix = str(item_type)[:1].upper()
        used = {i.upper() for i in self._repo.used_ids()}
        number = 1
        while f"{prefix}{number:03d}" in used:
            number += 1
        return f"{prefix}{number:03d}"

    def _require(self, item_id):
        item = self._repo.get(item_id)
        if item is None:
            raise ItemNotFoundError(f"Item ID not found: {item_id}")
        return item

    def allowed_statuses(self, item_id):
        return ALLOWED[self._require(item_id).status]

    def change_status(self, item_id, new_status, note=""):
        status = normalize_status(new_status)
        item = self._require(item_id)
        if status not in ALLOWED[item.status]:
            raise ValidationError(f"Cannot change {item.status} to {status}")
        note = note.strip()
        if status == "Claimed" and not note:
            raise ValidationError("Enter who claimed it and the proof shown")
        self._repo.update_status(item.item_id, status, note)
        return status

    def find_matches(self, item_id):
        """Open reports of the opposite type sharing a name word or the location."""
        item = self._require(item_id)
        words = set(item.name.lower().split())
        place = item.location.lower()
        scored = []
        for other in self._repo.get_all():
            if other.item_type == item.item_type or other.status == "Claimed":
                continue
            score = 2 * len(words & set(other.name.lower().split()))
            score += bool(place) and place == other.location.lower()
            if score:
                scored.append((score, other))
        return [other for _, other in sorted(scored, key=lambda p: -p[0])]

    def claim_match(self, item_id, other_id, note):
        first, second = self._require(item_id), self._require(other_id)
        if first.item_type == second.item_type:
            raise ValidationError("A match needs one Lost and one Found report")
        if "Claimed" in (first.status, second.status):
            raise ValidationError("One of these items is already claimed")
        if not note.strip():
            raise ValidationError("Enter who claimed it and the proof shown")
        self._repo.claim_pair(first, second, note.strip())

    def edit_item(self, item_id, name, description, location):
        item = self._require(item_id)
        item.name, item.description, item.location = name, description, location
        self._repo.update_details(item)

    def delete_item(self, item_id):
        self._repo.delete(item_id)

    def get_history(self, item_id):
        return self._repo.get_history(item_id)
