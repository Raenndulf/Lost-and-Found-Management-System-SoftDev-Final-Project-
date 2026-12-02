# LOST AND FOUND MANAGEMENT SYSTEM
# main.py for user interaction

import json
from datetime import date, datetime

from item_manager import (
    VALID_STATUSES,
    add_item,
    view_items,
    search_item,
    update_status,
    delete_item,
)

from file_handler import save_records, load_records


def menu():
    print("\n======== LOST AND FOUND MANAGEMENT SYSTEM ========")
    print("\n1. Add Item")
    print("2. View Items")
    print("3. Search Item")
    print("4. Update Status")
    print("5. Delete Item")
    print("6. Save and Exit")


def ask_status():
    print("Statuses:", ", ".join(VALID_STATUSES))
    return input("Enter status: ").strip().capitalize()


def ask_date():
    """Ask for a date; blank means today. Keeps asking until valid."""
    while True:
        value = input("Enter Date (YYYY-MM-DD, leave blank if today): ").strip()
        if not value:
            return date.today().isoformat()
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError:
            print("Invalid date format. Please use YYYY-MM-DD.")


def add_option(items):
    item = {
        "id": input("Enter Item ID: ").strip(),
        "name": input("Enter Item Name: ").strip(),
        "description": input("Enter Description: ").strip(),
        "location": input("Enter Location: ").strip(),
        "date_reported": ask_date(),
        "status": ask_status(),
    }

    try:
        add_item(items, item)
        print("Item added successfully!")
    except ValueError as error:
        print("Could not add item:", error)


def delete_option(items):
    item_id = input("Enter Item ID to delete: ").strip()
    if delete_item(items, item_id):
        print("Item Deleted!")
    else:
        print("Item ID not found.")


def search_option(items):
    keyword = input("Enter keyword: ").strip()
    result = search_item(items, keyword)

    if result:
        view_items(result)
    else:
        print("No matching item found.")


def update_option(items):
    item_id = input("Enter Item ID to update: ").strip()
    new_status = ask_status()

    try:
        if update_status(items, item_id, new_status):
            print("Status Updated!")
        else:
            print("Item ID not found.")
    except ValueError as error:
        print("Could not update status:", error)


def main():
    try:
        items = load_records()
    except json.JSONDecodeError as error:
        print("Records file is not valid JSON!", error)
        print("Starting with an empty list.")
        items = []
    except ValueError as error:
        print("Invalid records file!", error)
        print("Starting with an empty list.")
        items = []

    while True:
        menu()
        choice = input("Choose an option (1-6): ").strip()

        if choice == "1":
            add_option(items)
        elif choice == "2":
            view_items(items)
        elif choice == "3":
            search_option(items)
        elif choice == "4":
            update_option(items)
        elif choice == "5":
            delete_option(items)
        elif choice == "6":
            save_records(items)
            print("Records saved. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number from 1-6.")


if __name__ == "__main__":
    main()