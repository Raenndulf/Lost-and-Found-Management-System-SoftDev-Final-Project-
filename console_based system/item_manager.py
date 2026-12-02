# item_manager.py for data manipulation (CRUD)

VALID_STATUSES = ("Lost", "Found", "Claimed")


# Validating new item before adding it
def add_item(items, item):
    if not item["id"] or not item["name"]:
        raise ValueError("Item ID and name are required")

    if any(str(existing.get("id", "")).lower() == item["id"].lower() for existing in items):
        raise ValueError("Item ID already exists")

    if item["status"] not in VALID_STATUSES:
        raise ValueError("Invalid item status")

    items.append(item)


def view_items(items):
    if not items:
        print("No records found.")
        return

    print(f"\n{'ID':<8}{'Name':<18}{'Location':<18}{'Date':<12}{'Status':<10}")
    print("-" * 66)
    for item in items:
        print(
            f"{item.get('id', ''):<8}{item.get('name', ''):<18}"
            f"{item.get('location', ''):<18}{item.get('date_reported', ''):<12}"
            f"{item.get('status', ''):<10}"
        )
        print(f"    Description: {item.get('description', '')}")


def search_item(items, keyword):
    keyword = keyword.lower()
    return [item for item in items if keyword in item.get("name", "").lower()]


def update_status(items, item_id, new_status):
    if new_status not in VALID_STATUSES:
        raise ValueError("Invalid item status")

    for item in items:
        if item["id"].lower() == item_id.lower():
            item["status"] = new_status
            return True
    return False


def delete_item(items, item_id):
    for item in items:
        if item["id"].lower() == item_id.lower():
            items.remove(item)
            return True
    # Only reached after checking every item
    return False