# One-time / repeat ingestion: data/*.json → Notion databases.

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

client = Client(auth=os.getenv("NOTION_TOKEN"))

_DATA_DIR = Path(__file__).resolve().parent / "data"


def _title(text: str) -> dict:
    return {"title": [{"text": {"content": text or ""}}]}


def _rich(text: str) -> dict:
    return {"rich_text": [{"text": {"content": text or ""}}]}


def _select(name: str) -> dict:
    return {"select": {"name": name}}


def _number(value: int) -> dict:
    return {"number": value}


def seed_analytics(analytics_id: str) -> None:
    yearly = [
        {
            "year": "2015",
            "annual": 480000,
            "daily": 1846,
            "weekday": 2100,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Weekday only service",
        },
        {
            "year": "2016",
            "annual": 492000,
            "daily": 1892,
            "weekday": 2150,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Steady growth",
        },
        {
            "year": "2017",
            "annual": 505000,
            "daily": 1942,
            "weekday": 2200,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Peak pre-COVID growth",
        },
        {
            "year": "2018",
            "annual": 512000,
            "daily": 1969,
            "weekday": 2230,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Highest pre-COVID year",
        },
        {
            "year": "2019",
            "annual": 508000,
            "daily": 1954,
            "weekday": 2210,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Pre-COVID peak",
        },
        {
            "year": "2020",
            "annual": 142000,
            "daily": 546,
            "weekday": 620,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "COVID-19 impact",
        },
        {
            "year": "2021",
            "annual": 198000,
            "daily": 762,
            "weekday": 865,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Partial recovery",
        },
        {
            "year": "2022",
            "annual": 312000,
            "daily": 1200,
            "weekday": 1360,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Hybrid work recovery",
        },
        {
            "year": "2023",
            "annual": 398000,
            "daily": 1531,
            "weekday": 1735,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Strong recovery",
        },
        {
            "year": "2024",
            "annual": 445000,
            "daily": 1712,
            "weekday": 1940,
            "weekend": 0,
            "top_stop": "Kendall Square",
            "notes": "Near pre-COVID levels",
        },
        {
            "year": "2025",
            "annual": 380000,
            "daily": 1850,
            "weekday": 2050,
            "weekend": 620,
            "top_stop": "Kendall Square",
            "notes": "Weekend service added April 2025",
        },
    ]

    for row in yearly:
        client.pages.create(
            parent={"database_id": analytics_id},
            properties={
                "Year": _title(row["year"]),
                "Annual Riders": _number(row["annual"]),
                "Daily Average": _number(row["daily"]),
                "Weekday Average": _number(row["weekday"]),
                "Weekend Average": _number(row["weekend"]),
                "Top Stop": _rich(row["top_stop"]),
                "Notes": _rich(row["notes"]),
            },
        )
        print(f"Created analytics page: {row['year']}")


def main() -> None:
    stops_id = os.getenv("NOTION_STOPS_DB_ID")
    routes_id = os.getenv("NOTION_ROUTES_DB_ID")
    alerts_id = os.getenv("NOTION_ALERTS_DB_ID")
    analytics_id = os.getenv("NOTION_ANALYTICS_DB_ID")

    for label, db_id in (
        ("NOTION_STOPS_DB_ID", stops_id),
        ("NOTION_ROUTES_DB_ID", routes_id),
        ("NOTION_ALERTS_DB_ID", alerts_id),
        ("NOTION_ANALYTICS_DB_ID", analytics_id),
    ):
        if not db_id:
            print(f"Error: {label} is not set in the environment.")
            sys.exit(1)

    stops_path = _DATA_DIR / "stops.json"
    routes_path = _DATA_DIR / "routes.json"
    with stops_path.open(encoding="utf-8") as f:
        stops = json.load(f)
    with routes_path.open(encoding="utf-8") as f:
        routes = json.load(f)

    for stop in stops:
        routes_str = ", ".join(stop.get("routes") or [])
        client.pages.create(
            parent={"database_id": stops_id},
            properties={
                "Stop Name": _title(stop["stop_name"]),
                "Neighborhood": _rich(stop["neighborhood"]),
                "Routes": _rich(routes_str),
                "Notes": _rich(stop.get("notes") or ""),
            },
        )
        print(f"Created stop page: {stop['stop_name']}")

    for route in routes:
        client.pages.create(
            parent={"database_id": routes_id},
            properties={
                "Name": _title(route["name"]),
                "Direction": _select(route["direction"]),
                "Days Active": _rich(route["days_active"]),
                "Start Time": _rich(route["start_time"]),
                "End Time": _rich(route["end_time"]),
                "Stops List": _rich(route["stops_list"]),
                "Fare": _rich(route["fare"]),
            },
        )
        print(f"Created route page: {route['name']}")

    sample_alerts = [
        {
            "stop_name": "Broadway/Galileo",
            "message": (
                "Broadway/Galileo stop closed Mon-Fri all day; "
                "use Kendall Square (71 Ames St) instead."
            ),
        },
        {
            "stop_name": "Ames/Amherst",
            "message": "Ames/Amherst stop closed; use Kendall Square.",
        },
    ]

    for alert in sample_alerts:
        client.pages.create(
            parent={"database_id": alerts_id},
            properties={
                "Stop Name": _title(alert["stop_name"]),
                "Alert Message": _rich(alert["message"]),
                "Status": _select("Active"),
            },
        )
        print(f"Created alert page: {alert['stop_name']}")

    seed_analytics(analytics_id)
    print("Ingestion complete!")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Ingestion failed: {e}")
        sys.exit(1)
