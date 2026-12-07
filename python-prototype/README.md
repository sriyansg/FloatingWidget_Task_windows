# FloatingWidget Python Prototype

Dependency-free Tkinter prototype of the floating task widget.

Run from this folder:

```powershell
py .\main.py
```

It places a large orange arrow at the vertical center of both screen edges. Hover an arrow to expand the task list. Click a task to complete it, use `+` to add a task, and use `x` to delete one. Tasks are saved under `%LOCALAPPDATA%\FloatingWidgetPython\tasks.json`.

This prototype intentionally uses only Python's standard library. The existing WPF implementation remains in the parent folder.
