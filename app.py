from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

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

    def get_entries(self) -> Iterable[TimeEntry]:
        with self.storage_path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                yield TimeEntry(
                    timestamp=datetime.strptime(row["time"], TIME_FORMAT),
                    activity=row["activity"],
                    duration_minutes=int(row["duration"]),
                )

    def summary(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for entry in self.get_entries():
            totals[entry.activity] = totals.get(entry.activity, 0) + entry.duration_minutes
        return totals


def _html_page(entries: list[TimeEntry], summary: dict[str, int], message: str = "") -> str:
    rows = "\n".join(
        f"<tr><td>{e.timestamp.strftime(TIME_FORMAT)}</td><td>{e.activity}</td><td>{e.duration_minutes}</td></tr>"
        for e in entries
    )
    if not rows:
        rows = '<tr><td colspan="3">No entries yet.</td></tr>'

    summary_rows = "\n".join(
        f"<li><strong>{activity}</strong>: {minutes} min</li>"
        for activity, minutes in sorted(summary.items(), key=lambda item: item[1], reverse=True)
    )
    if not summary_rows:
        summary_rows = "<li>No summary yet.</li>"

    notice = f'<p style="color: #0a7f2e;">{message}</p>' if message else ""

    return f"""
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Time Usage Tracker</title>
  <style>
    body {{ font-family: Arial, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; }}
    form, table, .summary {{ margin-top: 1rem; }}
    input {{ margin-right: 0.5rem; padding: 0.35rem; }}
    button {{ padding: 0.4rem 0.8rem; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ border: 1px solid #ccc; padding: 0.5rem; text-align: left; }}
    th {{ background: #f7f7f7; }}
    .hint {{ color: #666; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>Time Usage Tracker</h1>
  <p class=\"hint\">Track time, activity, and duration in minutes.</p>
  {notice}
  <form method=\"POST\" action=\"/add\">
    <input name=\"activity\" placeholder=\"Activity\" required />
    <input name=\"duration\" type=\"number\" min=\"1\" placeholder=\"Duration (min)\" required />
    <input name=\"time\" placeholder=\"YYYY-MM-DD HH:MM:SS\" required />
    <button type=\"submit\">Add Entry</button>
  </form>

  <h2>Entries</h2>
  <table>
    <thead><tr><th>Time</th><th>Activity</th><th>Duration (min)</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>

  <h2>Summary</h2>
  <ul class=\"summary\">{summary_rows}</ul>
</body>
</html>
""".strip()


def app(environ: dict, start_response, tracker: TimeTracker):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    message = ""

    if method == "POST" and path == "/add":
        try:
            size = int(environ.get("CONTENT_LENGTH", "0") or 0)
        except ValueError:
            size = 0

        body = environ["wsgi.input"].read(size).decode("utf-8")
        form = parse_qs(body)
        activity = form.get("activity", [""])[0].strip()
        duration_text = form.get("duration", [""])[0].strip()
        time_text = form.get("time", [""])[0].strip()

        try:
            duration = int(duration_text)
            if duration <= 0:
                raise ValueError
            timestamp = datetime.strptime(time_text, TIME_FORMAT)
            if not activity:
                raise ValueError
            tracker.add_entry(TimeEntry(timestamp=timestamp, activity=activity, duration_minutes=duration))
            message = "Entry added successfully."
        except ValueError:
            message = "Invalid input. Use a positive duration and time format YYYY-MM-DD HH:MM:SS."

    entries = list(tracker.get_entries())
    page = _html_page(entries, tracker.summary(), message)

    start_response("200 OK", [("Content-Type", "text/html; charset=utf-8")])
    return [page.encode("utf-8")]


def main() -> None:
    tracker = TimeTracker(Path("time_log.csv"))

    def application(environ, start_response):
        return app(environ, start_response, tracker)

    host, port = "127.0.0.1", 8000
    print(f"Serving Time Usage Tracker at http://{host}:{port}")
    with make_server(host, port, application) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
