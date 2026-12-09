"""item_manager.py - business logic between the GUI and the database."""
from models import create_item, normalize_status


class ItemManager:
    def __init__(self, repository):
        self._repo = repository

    def add_item(self, item_type, item_id, name, description="", location="",
                 date_reported=None):
        """Build and validate the object first, then store it. Returns the Item."""
        item = create_item(item_type, item_id, name, description, location,
                           date_reported)
        self._repo.add(item)
        return item

    def list_items(self):
        return self._repo.get_all()

    def search_items(self, keyword):
        return self._repo.search(keyword)

    def change_status(self, item_id, new_status):
        status = normalize_status(new_status)
        self._repo.update_status(item_id, status)
        return status

    def delete_item(self, item_id):
        self._repo.delete(item_id)

    def get_history(self, item_id):
        return self._repo.get_history(item_id)
