# memory_manager.py

import json
import os

MEMORY_FILE = "active_memory.json"


def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {
            "last_worker": "",
            "last_project": "",
            "last_question": "",
            "pending_action": None,
            "last_context": ""
        }

    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)


def update_memory(key, value):
    memory = load_memory()
    memory[key] = value
    save_memory(memory)


def set_pending_action(action_data):
    memory = load_memory()
    memory["pending_action"] = action_data
    save_memory(memory)


def clear_pending_action():
    memory = load_memory()
    memory["pending_action"] = None
    save_memory(memory)