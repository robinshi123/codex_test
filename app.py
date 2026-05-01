from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass
class TimeEntry:
    timestamp: datetime
    activity: str
    duration_minutes: int

    def to_row(self) -> list[str]:
        return [self.timestamp.strftime(TIME_FORMAT), self.activity, str(self.duration_minutes)]


class TimeTracker:
    def __init__(self, storage_path: Path) -> None:
        self.storage_path = storage_path
        if not self.storage_path.exists():
            self._write_header()

    def _write_header(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with self.storage_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["time", "activity", "duration"])

    def add_entry(self, entry: TimeEntry) -> None:
        with self.storage_path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(entry.to_row())

    def get_entries(self) -> list[TimeEntry]:
        entries: list[TimeEntry] = []
        with self.storage_path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                entries.append(
                    TimeEntry(
                        timestamp=datetime.strptime(row["time"], TIME_FORMAT),
                        activity=row["activity"],
                        duration_minutes=int(row["duration"]),
                    )
                )
        return entries

    def summary(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for entry in self.get_entries():
            totals[entry.activity] = totals.get(entry.activity, 0) + entry.duration_minutes
        return totals


class TimeTrackerApp:
    def __init__(self, root: tk.Tk, tracker: TimeTracker) -> None:
        self.root = root
        self.tracker = tracker
        self.root.title("Time Usage Tracker")
        self.root.geometry("760x520")

        self._build_form()
        self._build_table()
        self._build_summary()
        self.refresh_view()

    def _build_form(self) -> None:
        form_frame = ttk.LabelFrame(self.root, text="Add Time Entry")
        form_frame.pack(fill="x", padx=12, pady=8)

        ttk.Label(form_frame, text="Activity").grid(row=0, column=0, padx=6, pady=6, sticky="w")
        self.activity_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.activity_var, width=28).grid(
            row=0, column=1, padx=6, pady=6
        )

        ttk.Label(form_frame, text="Duration (minutes)").grid(
            row=0, column=2, padx=6, pady=6, sticky="w"
        )
        self.duration_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.duration_var, width=12).grid(
            row=0, column=3, padx=6, pady=6
        )

        ttk.Label(form_frame, text=f"Time ({TIME_FORMAT})").grid(
            row=1, column=0, padx=6, pady=6, sticky="w"
        )
        self.time_var = tk.StringVar(value=datetime.now().strftime(TIME_FORMAT))
        ttk.Entry(form_frame, textvariable=self.time_var, width=28).grid(
            row=1, column=1, padx=6, pady=6
        )

        ttk.Button(form_frame, text="Add Entry", command=self.add_entry).grid(
            row=1, column=3, padx=6, pady=6, sticky="e"
        )

    def _build_table(self) -> None:
        table_frame = ttk.LabelFrame(self.root, text="Entries")
        table_frame.pack(fill="both", expand=True, padx=12, pady=8)

        columns = ("time", "activity", "duration")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)
        self.tree.heading("time", text="Time")
        self.tree.heading("activity", text="Activity")
        self.tree.heading("duration", text="Duration (min)")
        self.tree.column("time", width=220)
        self.tree.column("activity", width=300)
        self.tree.column("duration", width=120, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_summary(self) -> None:
        summary_frame = ttk.LabelFrame(self.root, text="Summary")
        summary_frame.pack(fill="x", padx=12, pady=8)
        self.summary_label = ttk.Label(summary_frame, text="No entries yet.")
        self.summary_label.pack(anchor="w", padx=8, pady=8)

    def add_entry(self) -> None:
        activity = self.activity_var.get().strip()
        duration_text = self.duration_var.get().strip()
        time_text = self.time_var.get().strip()

        if not activity:
            messagebox.showerror("Input Error", "Activity is required.")
            return

        try:
            duration = int(duration_text)
            if duration <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input Error", "Duration must be a positive whole number.")
            return

        try:
            timestamp = datetime.strptime(time_text, TIME_FORMAT)
        except ValueError:
            messagebox.showerror("Input Error", f"Time must match {TIME_FORMAT}.")
            return

        self.tracker.add_entry(
            TimeEntry(timestamp=timestamp, activity=activity, duration_minutes=duration)
        )
        self.activity_var.set("")
        self.duration_var.set("")
        self.time_var.set(datetime.now().strftime(TIME_FORMAT))
        self.refresh_view()

    def refresh_view(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        entries = self.tracker.get_entries()
        for entry in entries:
            self.tree.insert(
                "", "end", values=(entry.timestamp.strftime(TIME_FORMAT), entry.activity, entry.duration_minutes)
            )

        totals = self.tracker.summary()
        if not totals:
            self.summary_label.config(text="No entries yet.")
            return

        summary_text = " | ".join(
            f"{activity}: {minutes} min"
            for activity, minutes in sorted(totals.items(), key=lambda item: item[1], reverse=True)
        )
        self.summary_label.config(text=summary_text)


def main() -> None:
    tracker = TimeTracker(Path("time_log.csv"))
    root = tk.Tk()
    TimeTrackerApp(root, tracker)
    root.mainloop()


if __name__ == "__main__":
    main()
