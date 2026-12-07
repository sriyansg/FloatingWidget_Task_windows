from __future__ import annotations

import ctypes
import json
import os
import tkinter as tk
from dataclasses import asdict, dataclass
from ctypes import wintypes
from pathlib import Path
from tkinter import ttk
import math


BG = "#1a1513"
PANEL_BORDER = "#b56e4d"
INK = "#fff4e8"
MUTED = "#b9a7a0"
ACCENT = "#ff9a61"
SURFACE = "#211a17"
PRIORITY_COLORS = {"High": "#e67a55", "Medium": "#d9a24a", "Low": "#9e8a7b"}
FONT = ("Segoe UI", 10)

if os.name == "nt":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


@dataclass
class Task:
    title: str
    priority: str = "Medium"
    complete: bool = False


class Widget:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("FloatingWidget Python Prototype")
        self.tasks = self.load_tasks()
        self.position = self.load_position()
        self.edges = [Edge(self, True)]
        self.root.after(900, self.check_fullscreen)

    @property
    def storage_path(self) -> Path:
        base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FloatingWidgetPython"
        return base / "tasks.json"

    def load_tasks(self) -> list[Task]:
        try:
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
            return [Task(**item) for item in data]
        except (OSError, ValueError, TypeError):
            return [
                Task("Plan the next small step", "High"),
                Task("Review today's notes", "Medium"),
                Task("Take a proper break", "Low"),
            ]

    def save_tasks(self) -> None:
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            self.storage_path.write_text(json.dumps([asdict(t) for t in self.tasks], indent=2), encoding="utf-8")
        except OSError:
            pass

    @property
    def settings_path(self) -> Path:
        return self.storage_path.with_name("settings.json")

    def load_position(self) -> tuple[int, int] | None:
        try:
            value = json.loads(self.settings_path.read_text(encoding="utf-8"))
            return int(value["x"]), int(value["y"])
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def save_position(self, x: int, y: int) -> None:
        self.position = (x, y)
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(json.dumps({"x": x, "y": y}), encoding="utf-8")
        except OSError:
            pass

    def refresh(self) -> None:
        self.save_tasks()
        for edge in self.edges:
            edge.refresh()

    def check_fullscreen(self) -> None:
        hidden = is_borderless_fullscreen()
        for edge in self.edges:
            edge.set_hidden(hidden)
        self.root.after(900, self.check_fullscreen)

    def run(self) -> None:
        for edge in self.edges:
            edge.show()
        self.root.mainloop()


class Edge:
    def __init__(self, app: Widget, right: bool) -> None:
        self.app = app
        self.right = right
        self.expanded = False
        self.hide_job: str | None = None
        self.window = tk.Toplevel(app.root)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg=BG)
        if os.name == "nt":
            self.window.wm_attributes("-transparentcolor", BG)
        self.window.bind("<Enter>", self.expand)
        self.window.bind("<Leave>", self.schedule_collapse)
        self.window.bind("<ButtonPress-1>", self.start_drag)
        self.window.bind("<B1-Motion>", self.drag)
        self.window.bind("<ButtonRelease-1>", self.finish_drag)
        self.build()

    def build(self) -> None:
        self.window.geometry("28x40")
        self.body = tk.Frame(self.window, bg=BG)
        self.body.pack(fill="both", expand=True)
        if self.right:
            self.panel = self.make_panel()
            self.panel.pack(side="left", fill="y")
        self.arrow = tk.Canvas(self.body, width=28, height=40, bg=BG, highlightthickness=0)
        self.arrow.pack(side="right" if self.right else "left")
        if self.right:
            self.arrow.create_line(5, 20, 17, 20, fill=ACCENT, width=1.5, capstyle=tk.ROUND)
            self.arrow.create_line(13, 15, 18, 20, 13, 25, fill=ACCENT, width=1.5, capstyle=tk.ROUND, joinstyle=tk.ROUND)
        else:
            self.arrow.create_line(23, 20, 11, 20, fill=ACCENT, width=1.5, capstyle=tk.ROUND)
            self.arrow.create_line(15, 15, 10, 20, 15, 25, fill=ACCENT, width=1.5, capstyle=tk.ROUND, joinstyle=tk.ROUND)
        self.arrow.bind("<Enter>", self.expand)
        self.arrow.bind("<Leave>", self.schedule_collapse)
        if not self.right:
            self.panel = self.make_panel()
            self.panel.pack(side="right", fill="y")

    def make_panel(self) -> tk.Frame:
        panel = tk.Frame(self.body, bg=SURFACE, highlightbackground=PANEL_BORDER, highlightthickness=1, width=280)
        header = tk.Frame(panel, bg=SURFACE)
        header.pack(fill="x", padx=13, pady=(11, 7))
        tk.Label(header, text="Focus list", bg=SURFACE, fg=INK, font=("Segoe UI Semibold", 11)).pack(side="left")
        tk.Button(header, text="+", command=self.add_task, bg=ACCENT, fg="#1a1513", relief="flat", font=("Segoe UI Semibold", 10), width=2, cursor="hand2").pack(side="right")
        self.list_frame = tk.Frame(panel, bg=SURFACE)
        self.list_frame.pack(fill="both", expand=True, padx=13, pady=(0, 11))
        return panel

    def refresh(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        for index, task in enumerate(self.app.tasks):
            row = tk.Frame(self.list_frame, bg=SURFACE)
            row.pack(fill="x", pady=5)
            color = PRIORITY_COLORS.get(task.priority, PRIORITY_COLORS["Medium"])
            tk.Label(row, text="●", fg=color, bg=SURFACE, font=("Segoe UI", 10)).pack(side="left")
            label = tk.Label(row, text=task.title, fg=INK, bg=SURFACE, anchor="w", wraplength=195, font=("Segoe UI", 10))
            if task.complete:
                label.configure(font=("Segoe UI", 10, "overstrike"), fg="#806f65")
            label.pack(side="left", fill="x", expand=True, padx=5)
            label.bind("<Button-1>", lambda _event, i=index: self.toggle(i))
            tk.Button(row, text="×", command=lambda i=index: self.delete(i), bg=SURFACE, fg=MUTED, relief="flat", font=("Segoe UI", 12), width=2, cursor="hand2").pack(side="right")
        self.reposition()

    def add_task(self) -> None:
        dialog = tk.Toplevel(self.window)
        dialog.title("Add task")
        dialog.attributes("-topmost", True)
        tk.Label(dialog, text="Task", padx=10, pady=8).grid(row=0, column=0, sticky="w")
        entry = tk.Entry(dialog, width=32)
        entry.grid(row=0, column=1, padx=10, pady=8)
        priority = ttk.Combobox(dialog, values=list(PRIORITY_COLORS), state="readonly", width=10)
        priority.set("Medium")
        priority.grid(row=1, column=1, padx=10, pady=4, sticky="w")
        tk.Label(dialog, text="Priority", padx=10).grid(row=1, column=0, sticky="w")
        def save() -> None:
            if entry.get().strip():
                self.app.tasks.insert(0, Task(entry.get().strip(), priority.get()))
                self.app.refresh()
                dialog.destroy()
        tk.Button(dialog, text="Add", command=save).grid(row=2, column=1, padx=10, pady=10, sticky="e")
        entry.focus_set()

    def toggle(self, index: int) -> None:
        self.app.tasks[index].complete = not self.app.tasks[index].complete
        self.app.refresh()

    def delete(self, index: int) -> None:
        self.app.tasks.pop(index)
        self.app.refresh()

    def expand(self, _event=None) -> None:
        if self.expanded:
            return
        if self.hide_job:
            self.window.after_cancel(self.hide_job)
            self.hide_job = None
        self.expanded = True
        self.panel.pack_forget()
        self.arrow.pack_forget()
        if self.right:
            self.panel.pack(side="left", fill="y")
            self.arrow.pack(side="right")
        else:
            self.arrow.pack(side="left")
            self.panel.pack(side="right", fill="y")
        self.window.update_idletasks()
        self.reposition()

    def schedule_collapse(self, _event=None) -> None:
        if self.hide_job:
            self.window.after_cancel(self.hide_job)
        self.hide_job = self.window.after(250, self.collapse)

    def collapse(self) -> None:
        self.hide_job = None
        pointer = self.window.winfo_pointerxy()
        if self.window.winfo_containing(*pointer) is not None:
            return
        self.expanded = False
        self.panel.pack_forget()
        self.arrow.pack_forget()
        self.arrow.pack(side="right" if self.right else "left")
        self.window.update_idletasks()
        self.reposition()

    def reposition(self) -> None:
        width = self.window.winfo_reqwidth()
        height = self.window.winfo_reqheight()
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        if self.app.position:
            saved_x, saved_y = self.app.position
            x = 0 if saved_x <= screen_w // 2 else screen_w - width
            y = min(max(0, saved_y), screen_h - height)
        else:
            x = screen_w - width if self.right else 0
            y = max(0, (screen_h - height) // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")

    def start_drag(self, event) -> None:
        self.drag_offset = (event.x_root - self.window.winfo_x(), event.y_root - self.window.winfo_y())

    def drag(self, event) -> None:
        offset_x, offset_y = getattr(self, "drag_offset", (event.x, event.y))
        x = event.x_root - offset_x
        y = min(max(0, event.y_root - offset_y), self.window.winfo_screenheight() - self.window.winfo_height())
        self.window.geometry(f"+{x}+{y}")

    def finish_drag(self, _event=None) -> None:
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        width = self.window.winfo_width()
        x = 0 if self.window.winfo_x() + width // 2 < screen_w // 2 else screen_w - width
        y = min(max(0, self.window.winfo_y()), screen_h - self.window.winfo_height())
        self.right = x > 0
        self.app.save_position(x, y)
        self.window.geometry(f"+{x}+{y}")
        if self.expanded:
            self.panel.pack_forget()
            self.arrow.pack_forget()
            if self.right:
                self.panel.pack(side="left", fill="y")
                self.arrow.pack(side="right")
            else:
                self.arrow.pack(side="left")
                self.panel.pack(side="right", fill="y")
            self.reposition()

    def set_hidden(self, hidden: bool) -> None:
        if hidden and self.window.state() != "withdrawn":
            self.window.withdraw()
        elif not hidden and self.window.state() == "withdrawn":
            self.window.deiconify()

    def show(self) -> None:
        self.refresh()
        self.window.deiconify()
        self.reposition()


def is_borderless_fullscreen() -> bool:
    if os.name != "nt":
        return False
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    class_name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, class_name, len(class_name))
    if class_name.value in {"Progman", "WorkerW", "Shell_TrayWnd", "Windows.UI.Core.CoreWindow"}:
        return False
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    monitor = user32.MonitorFromWindow(hwnd, 2)
    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(info)
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    style = user32.GetWindowLongW(hwnd, -16)
    caption = 0x00C00000
    return (style & caption) == 0 and rect.left <= info.rcMonitor.left and rect.top <= info.rcMonitor.top and rect.right >= info.rcMonitor.right and rect.bottom >= info.rcMonitor.bottom


if __name__ == "__main__":
    Widget().run()
