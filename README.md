# Time Usage Tracker (Web App)

This project is now a **web app** to track time usage with:
- **time**
- **activity**
- **duration** (minutes)

## Run

```bash
python app.py
```

Then open:

```text
http://127.0.0.1:8000
```

## Features
- Add entries through a web form.
- View all entries in an HTML table.
- View summary totals grouped by activity.
- Data is persisted to `time_log.csv`.

## Input format
- `time` must be in: `YYYY-MM-DD HH:MM:SS`
- `duration` must be a positive integer.
