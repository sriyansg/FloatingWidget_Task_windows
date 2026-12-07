# FloatingWidget

A lightweight Python desktop task widget with edge arrows and an expandable priority list.

## Run

Requires Python 3 with Tkinter (included in the standard Windows Python installer):

```powershell
cd python-prototype
py -3 .\main.py
```

Hover the orange arrow at either screen edge to open the task list. Click a task to mark it complete, use `+` to add a task with High, Medium, or Low priority, and use `x` to remove one. Tasks are stored under `%LOCALAPPDATA%\FloatingWidgetPython\tasks.json`.

The Python implementation uses only the standard library. See [python-prototype/README.md](python-prototype/README.md) for details.
