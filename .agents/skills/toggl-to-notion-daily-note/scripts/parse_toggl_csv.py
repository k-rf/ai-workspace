"""Parse a Toggl Track Detailed Report CSV into structured JSON for Notion Daily Note sync."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = {"Description", "Project", "Client", "Start date", "Start time"}


def _clean_field(value: str | None, *, treat_dash_as_empty: bool = False) -> str:
    text = (value or "").strip()
    if treat_dash_as_empty and text == "-":
        return ""
    return text


def build_category(client: str, project: str) -> str:
    """Combine Client and Project into Notion's `<Client>/<Project>` select value."""
    if client and project:
        return f"{client}/{project}"
    return project or client


def parse_toggl_csv(csv_path: Path, day_start_hour: int = 5) -> dict[str, Any]:
    """Read a Toggl Track Detailed Report CSV and aggregate items by key and logical date."""
    if not 0 <= day_start_hour <= 23:
        raise SystemExit(f"Invalid --day-start-hour: {day_start_hour} (expected 0..23)")
    if not csv_path.is_file():
        raise SystemExit(f"CSV file not found: {csv_path}")

    skipped_rows: list[dict[str, Any]] = []
    midnight_entries: list[dict[str, Any]] = []
    unique_dates: dict[tuple[str, str], set[str]] = defaultdict(set)
    unique_counts: dict[tuple[str, str], int] = defaultdict(int)
    daily_earliest: dict[str, dict[tuple[str, str], datetime]] = defaultdict(dict)

    total_rows = 0
    parsed_rows = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp)
        fieldnames = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - fieldnames)
        if missing:
            raise SystemExit(f"Missing required CSV columns: {', '.join(missing)}")

        for row_num, row in enumerate(reader, start=2):
            total_rows += 1
            description = _clean_field(row.get("Description"))
            client = _clean_field(row.get("Client"), treat_dash_as_empty=True)
            project = _clean_field(row.get("Project"), treat_dash_as_empty=True)
            category = build_category(client, project)
            start_date = _clean_field(row.get("Start date"))
            start_time = _clean_field(row.get("Start time"))
            stop_date = _clean_field(row.get("Stop date"))
            stop_time = _clean_field(row.get("Stop time"))

            if not description:
                skipped_rows.append(
                    {
                        "row": row_num,
                        "start_date": start_date,
                        "start_time": start_time,
                        "category": category,
                    }
                )
                continue

            try:
                start_dt = datetime.strptime(f"{start_date} {start_time}", "%Y-%m-%d %H:%M:%S")
            except ValueError as exc:
                raise SystemExit(
                    f"Invalid Start date/time at row {row_num}: {start_date} {start_time}"
                ) from exc

            is_pre_cutoff = day_start_hour > 0 and start_dt.hour < day_start_hour
            logical_date = start_dt.date() - timedelta(days=1) if is_pre_cutoff else start_dt.date()
            assigned_date = logical_date.isoformat()

            if is_pre_cutoff or (stop_date and stop_date != start_date):
                midnight_entries.append(
                    {
                        "row": row_num,
                        "description": description,
                        "category": category,
                        "start_date": start_date,
                        "start_time": start_time,
                        "stop_date": stop_date,
                        "stop_time": stop_time,
                        "assigned_date": assigned_date,
                    }
                )

            key = (description, category)
            parsed_rows += 1
            unique_dates[key].add(assigned_date)
            unique_counts[key] += 1

            prev_dt = daily_earliest[assigned_date].get(key)
            if prev_dt is None or start_dt < prev_dt:
                daily_earliest[assigned_date][key] = start_dt

    unique_items = [
        {
            "name": name,
            "category": category,
            "dates": sorted(dates),
            "row_count": unique_counts[(name, category)],
        }
        for (name, category), dates in unique_dates.items()
    ]
    unique_items.sort(key=lambda item: (item["dates"][0], item["name"], item["category"]))

    by_date: dict[str, list[dict[str, str]]] = {}
    for date_str in sorted(daily_earliest):
        sorted_entries = sorted(
            daily_earliest[date_str].items(),
            key=lambda pair: (pair[1], pair[0][0], pair[0][1]),
        )
        by_date[date_str] = [
            {
                "name": name,
                "category": category,
                "first_start": first_dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for (name, category), first_dt in sorted_entries
        ]

    return {
        "summary": {
            "total_rows": total_rows,
            "parsed_rows": parsed_rows,
            "skipped_rows_count": len(skipped_rows),
            "unique_items_count": len(unique_items),
            "days_count": len(by_date),
            "day_start_hour": day_start_hour,
        },
        "unique_items": unique_items,
        "by_date": by_date,
        "midnight_entries": midnight_entries,
        "skipped_rows": skipped_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Aggregate a Toggl Track Detailed Report CSV for Notion Daily Note sync."
    )
    parser.add_argument("csv_path", type=Path, help="Path to the Toggl Detailed Report CSV file.")
    parser.add_argument(
        "--day-start-hour",
        type=int,
        default=5,
        help="Hour (0-23) when a logical day starts (default: 5; entries before go to prev day).",
    )
    args = parser.parse_args()
    result = parse_toggl_csv(args.csv_path, day_start_hour=args.day_start_hour)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
