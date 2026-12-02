#file_handle.py use for storing the data gathered from the users (file handling)

import json

DEFAULT_FILE = "lost_and_found_records.json"


def save_records(items, filename=DEFAULT_FILE):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(items, file, indent=2)


def load_records(filename=DEFAULT_FILE):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError("Records must be stored as a list")

        return records

    except FileNotFoundError:
        return []