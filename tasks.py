# tasks.py
# Plain Python functions that manage your to-do list.
# There is NO AI in this file. The AI will call these functions later (Step 4).
#
# Every task is a dictionary like this:
#   {"id": 1, "title": "Buy groceries", "due_date": "2026-12-13", "status": "pending"}
#
# All the tasks are kept in a list and saved in the file tasks.json.

import json
import os

# The file where the tasks are saved.
TASKS_FILE = "tasks.json"


# ---------- Reading and writing the file ----------

def load_tasks():
    """Read the tasks from tasks.json and return them as a list."""
    # If the file doesn't exist yet (first run), start with an empty list.
    if not os.path.exists(TASKS_FILE):
        return []

    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        # The file is broken (for example, edited by hand by mistake).
        print(f"Warning: {TASKS_FILE} is not valid JSON. Starting with an empty list.")
        return []


def save_tasks(tasks):
    """Write the list of tasks to tasks.json."""
    with open(TASKS_FILE, "w", encoding="utf-8") as file:
        # indent=2 makes the file easy for humans to read
        json.dump(tasks, file, indent=2)


def find_task(tasks, task_id):
    """Return the task with this id, or None if there is no such task."""
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None


# ---------- The 4 tools ----------
# Each function returns a short text message.
# That message is what the AI will read to know what happened.

def add_task(title, due_date=None):
    """Add a new pending task. due_date is optional (format: YYYY-MM-DD)."""
    tasks = load_tasks()

    # New id = biggest existing id + 1 (so ids are never reused after a delete).
    new_id = 1
    for task in tasks:
        if task["id"] >= new_id:
            new_id = task["id"] + 1

    new_task = {
        "id": new_id,
        "title": title,
        "due_date": due_date,
        "status": "pending",
    }
    tasks.append(new_task)
    save_tasks(tasks)

    if due_date:
        return f"Added task {new_id}: '{title}' (due {due_date})."
    return f"Added task {new_id}: '{title}'."


def list_tasks(status=None):
    """Return the tasks as text. status can be "pending", "done" or None (all tasks)."""
    tasks = load_tasks()

    # Keep only the tasks with the wanted status (if a status was given).
    if status:
        tasks = [task for task in tasks if task["status"] == status]

    if not tasks:
        if status:
            return f"There are no {status} tasks."
        return "The to-do list is empty."

    lines = []
    for task in tasks:
        line = f"{task['id']}. [{task['status']}] {task['title']}"
        if task["due_date"]:
            line += f" (due {task['due_date']})"
        lines.append(line)
    return "\n".join(lines)


def complete_task(task_id):
    """Mark the task with this id as done."""
    tasks = load_tasks()
    task = find_task(tasks, task_id)

    if task is None:
        return f"Error: there is no task with id {task_id}."
    if task["status"] == "done":
        return f"Task {task_id} ('{task['title']}') is already done."

    task["status"] = "done"
    save_tasks(tasks)
    return f"Marked task {task_id} ('{task['title']}') as done."


def delete_task(task_id):
    """Delete the task with this id."""
    tasks = load_tasks()
    task = find_task(tasks, task_id)

    if task is None:
        return f"Error: there is no task with id {task_id}."

    tasks.remove(task)
    save_tasks(tasks)
    return f"Deleted task {task_id} ('{task['title']}')."


# ---------- Quick test ----------
# This part only runs when you start this file directly:  python tasks.py
# It does NOT run when another file imports tasks.py.

if __name__ == "__main__":
    # Use a separate test file, so your real tasks.json is not touched.
    TASKS_FILE = "test_tasks.json"

    print(add_task("Buy groceries", "2026-12-13"))
    print(add_task("Call mom"))
    print(add_task("Finish homework", "2026-12-15"))
    print()
    print("All tasks:")
    print(list_tasks())
    print()
    print(complete_task(2))
    print(complete_task(2))     # already done
    print(delete_task(1))
    print(delete_task(99))      # does not exist -> friendly error
    print()
    print("Pending tasks:")
    print(list_tasks("pending"))
    print()
    print("Done tasks:")
    print(list_tasks("done"))

    # Clean up the test file.
    os.remove(TASKS_FILE)
    print("\nTest finished, test file removed.")
