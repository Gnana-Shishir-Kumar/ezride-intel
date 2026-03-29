# Notion tools for ezride-intel.

import os
from datetime import datetime

from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

client = Client(auth=os.getenv("NOTION_TOKEN"))


def _db_label(database_id: str) -> str:
    mapping = [
        (os.getenv("NOTION_ROUTES_DB_ID"), "Routes"),
        (os.getenv("NOTION_STOPS_DB_ID"), "Stops"),
        (os.getenv("NOTION_ALERTS_DB_ID"), "Alerts"),
        (os.getenv("NOTION_QUERY_LOG_DB_ID"), "Query log"),
    ]
    for eid, label in mapping:
        if eid and database_id == eid:
            return label
    return "Notion database"


def _safe_title_text(props: dict, key: str) -> str:
    """Concatenate all title segments; path: title[].text.content or plain_text."""
    prop = props.get(key) or {}
    parts = prop.get("title") or []
    chunks: list[str] = []
    for item in parts:
        if not isinstance(item, dict):
            continue
        text_obj = item.get("text") or {}
        content = text_obj.get("content")
        if content is None:
            content = item.get("plain_text") or ""
        chunks.append(str(content))
    return "".join(chunks)


def _safe_rich_text(props: dict, key: str) -> str:
    """Concatenate all rich_text segments; path: rich_text[].text.content or plain_text."""
    prop = props.get(key) or {}
    parts = prop.get("rich_text") or []
    chunks: list[str] = []
    for item in parts:
        if not isinstance(item, dict):
            continue
        text_obj = item.get("text") or {}
        content = text_obj.get("content")
        if content is None:
            content = item.get("plain_text") or ""
        chunks.append(str(content))
    return "".join(chunks)


def _safe_select_name(props: dict, key: str) -> str:
    prop = props.get(key) or {}
    sel = prop.get("select") or {}
    return str(sel.get("name") or "")


def _routes_field_from_rich(props: dict, key: str = "Routes") -> list[str]:
    raw = _safe_rich_text(props, key).strip()
    if not raw:
        return []
    if ", " in raw:
        return [p.strip() for p in raw.split(",") if p.strip()]
    return [raw]


def _primary_data_source_id(database_id: str) -> str:
    db = client.databases.retrieve(database_id=database_id)
    sources = db.get("data_sources") or []
    if not sources:
        raise RuntimeError(f"No data_sources for database_id={database_id!r}")
    first = sources[0] or {}
    return str(first.get("id") or "")


def _query_database_pages(database_id: str, filter_obj: dict | None = None) -> list:
    """Query all pages; supports notion-client 2 (databases.query) and 3 (data_sources.query)."""
    results: list = []
    start_cursor = None
    if hasattr(client.databases, "query"):
        while True:
            kwargs: dict = {"database_id": database_id, "page_size": 100}
            if filter_obj is not None:
                kwargs["filter"] = filter_obj
            if start_cursor:
                kwargs["start_cursor"] = start_cursor
            resp = client.databases.query(**kwargs)
            results.extend(resp.get("results", []))
            if not resp.get("has_more"):
                break
            start_cursor = resp.get("next_cursor")
        return results

    ds_id = _primary_data_source_id(database_id)
    while True:
        kwargs: dict = {"data_source_id": ds_id, "page_size": 100}
        if filter_obj is not None:
            kwargs["filter"] = filter_obj
        if start_cursor:
            kwargs["start_cursor"] = start_cursor
        resp = client.data_sources.query(**kwargs)
        results.extend(resp.get("results", []))
        if not resp.get("has_more"):
            break
        start_cursor = resp.get("next_cursor")
    return results


def _route_from_page(page: dict) -> dict:
    props = page.get("properties") or {}
    return {
        "name": _safe_title_text(props, "Name"),
        "direction": _safe_select_name(props, "Direction"),
        "days_active": _safe_rich_text(props, "Days Active"),
        "start_time": _safe_rich_text(props, "Start Time"),
        "end_time": _safe_rich_text(props, "End Time"),
        "stops_list": _safe_rich_text(props, "Stops List"),
        "fare": _safe_rich_text(props, "Fare"),
    }


def _stop_from_page(page: dict) -> dict:
    props = page.get("properties") or {}
    return {
        "stop_name": _safe_title_text(props, "Stop Name"),
        "neighborhood": _safe_rich_text(props, "Neighborhood"),
        "routes": _routes_field_from_rich(props, "Routes"),
        "notes": _safe_rich_text(props, "Notes"),
    }


def _alert_from_page(page: dict) -> dict:
    props = page.get("properties") or {}
    name = _safe_title_text(props, "Name")
    if not name:
        name = _safe_title_text(props, "Stop Name")
    return {
        "name": name,
        "alert_message": _safe_rich_text(props, "Alert Message"),
        "direction": _safe_rich_text(props, "Direction"),
        "status": _safe_select_name(props, "Status"),
    }


def _print_first_item(out: list) -> None:
    if out:
        print(f"[Notion MCP] first parsed item: {out[0]}")


def get_all_routes() -> list[dict]:
    db_id = os.getenv("NOTION_ROUTES_DB_ID")
    if not db_id:
        print("[Notion MCP] Error: NOTION_ROUTES_DB_ID is not set.")
        return []
    print(f"[Notion MCP] → Querying {_db_label(db_id)}...")
    try:
        pages = _query_database_pages(db_id)
        results = pages
        if results:
            first_props = results[0].get("properties", {})
            print("RAW ROUTE KEYS:", list(first_props.keys()))
            for key, val in first_props.items():
                print(f"  {key}: {val}")
        out = [_route_from_page(p) for p in pages]
        print(f"[Notion MCP] ✓ Retrieved {len(out)} results")
        _print_first_item(out)
        return out
    except Exception as e:
        print(f"[Notion MCP] Error querying routes: {e}")
        return []


def get_all_stops() -> list[dict]:
    db_id = os.getenv("NOTION_STOPS_DB_ID")
    if not db_id:
        print("[Notion MCP] Error: NOTION_STOPS_DB_ID is not set.")
        return []
    print(f"[Notion MCP] → Querying {_db_label(db_id)}...")
    try:
        pages = _query_database_pages(db_id)
        out = [_stop_from_page(p) for p in pages]
        print(f"[Notion MCP] ✓ Retrieved {len(out)} results")
        _print_first_item(out)
        return out
    except Exception as e:
        print(f"[Notion MCP] Error querying all stops: {e}")
        return []


def get_stops_near(neighborhood: str) -> list[dict]:
    db_id = os.getenv("NOTION_STOPS_DB_ID")
    if not db_id:
        print("[Notion MCP] Error: NOTION_STOPS_DB_ID is not set.")
        return []
    print(f"[Notion MCP] → Querying {_db_label(db_id)}...")
    try:
        filt = {
            "property": "Neighborhood",
            "rich_text": {"contains": neighborhood},
        }
        pages = _query_database_pages(db_id, filter_obj=filt)
        out = [_stop_from_page(p) for p in pages]
        print(f"[Notion MCP] ✓ Retrieved {len(out)} results")
        return out
    except Exception as e:
        print(f"[Notion MCP] Error querying stops: {e}")
        return []


def get_active_alerts() -> list[dict]:
    db_id = os.getenv("NOTION_ALERTS_DB_ID")
    if not db_id:
        print("[Notion MCP] Error: NOTION_ALERTS_DB_ID is not set.")
        return []
    print(f"[Notion MCP] → Querying {_db_label(db_id)}...")
    try:
        filt = {"property": "Status", "select": {"equals": "Active"}}
        pages = _query_database_pages(db_id, filter_obj=filt)
        out = [_alert_from_page(p) for p in pages]
        print(f"[Notion MCP] ✓ Retrieved {len(out)} results")
        _print_first_item(out)
        return out
    except Exception as e:
        print(f"[Notion MCP] Error querying alerts: {e}")
        return []


def get_alerts_with_ids():
    """Same as get_active_alerts but includes page_id"""
    try:
        response = client.databases.query(
            database_id=os.getenv("NOTION_ALERTS_DB_ID")
        )
        alerts = []
        for page in response.get("results", []):
            props = page.get("properties", {})
            name = props.get("Name", {}).get("title", [{}])
            name_val = name[0].get("text", {}).get("content", "") if name else ""
            msg = props.get("Alert Message", {}).get("rich_text", [{}])
            msg_val = msg[0].get("text", {}).get("content", "") if msg else ""
            status = props.get("Status", {}).get("select", {})
            status_val = status.get("name", "") if status else ""
            alerts.append({
                "page_id": page["id"],
                "name": name_val,
                "alert_message": msg_val,
                "status": status_val
            })
        return alerts
    except Exception as e:
        print(f"ERROR in get_alerts_with_ids: {e}")
        return []


def resolve_alert(page_id: str):
    """Update alert status to Resolved using pages.update"""
    try:
        print(f"[Notion MCP] → Updating alert {page_id} to Resolved...")
        client.pages.update(
            page_id=page_id,
            properties={
                "Status": {"select": {"name": "Resolved"}}
            }
        )
        print(f"[Notion MCP] ✓ Alert marked as Resolved in Notion")
        return True
    except Exception as e:
        print(f"ERROR in resolve_alert: {e}")
        return False


def get_recent_queries() -> list[str]:
    db_id = os.getenv("NOTION_QUERY_LOG_DB_ID")
    if not db_id:
        return []
    try:
        if hasattr(client.databases, "query"):
            response = client.databases.query(
                database_id=db_id,
                sorts=[{"property": "Timestamp", "direction": "descending"}],
                page_size=8,
            )
            pages = response.get("results", [])
        else:
            pages = _query_database_pages(db_id)[:8]

        queries = []
        for page in pages:
            props = page.get("properties", {})
            title = props.get("Question", {}).get("title", [])
            first = title[0] if title else {}
            question = (
                ((first.get("text") or {}).get("content"))
                or first.get("plain_text")
                or ""
            )
            if question:
                queries.append(question)

        seen = set()
        unique = []
        for q in queries:
            if q not in seen:
                seen.add(q)
                unique.append(q)
        return unique[:6]
    except Exception:
        return []


def get_analytics():
    try:
        db_id = os.getenv("NOTION_ANALYTICS_DB_ID")
        if not db_id:
            return []
        pages = _query_database_pages(db_id)
        analytics = []
        for page in pages:
            props = page.get("properties", {})
            year = props.get("Year", {}).get("title", [{}])
            year_val = year[0].get("text", {}).get("content", "") if year else ""
            analytics.append({
                "year": year_val,
                "annual_riders": props.get("Annual Riders", {}).get("number", 0),
                "daily_average": props.get("Daily Average", {}).get("number", 0),
                "weekday_average": props.get("Weekday Average", {}).get("number", 0),
                "weekend_average": props.get("Weekend Average", {}).get("number", 0),
                "notes": props.get("Notes", {}).get("rich_text", [{}])[0].get("text", {}).get("content", "") if props.get("Notes", {}).get("rich_text") else ""
            })
        analytics.sort(key=lambda x: x.get("year", ""))
        print(f"[Notion MCP] ✓ Retrieved {len(analytics)} analytics records")
        return analytics
    except Exception as e:
        print(f"ERROR in get_analytics: {e}")
        return []


def create_trip_plan(origin: str, destination: str,
                     route_info: str, stops: list):
    """Creates a new Notion page with trip details
       using blocks.children.append"""
    try:
        print(f"[Notion MCP] → Creating trip plan page in Notion...")

        # Create the page first in Query Log DB
        # (reuse existing DB, no new DB needed)
        page = client.pages.create(
            parent={"database_id": os.getenv("NOTION_QUERY_LOG_DB_ID")},
            properties={
                "Question": {"title": [{"text": {
                    "content": f"Trip Plan: {origin} → {destination}"
                }}]},
                "Answer": {"rich_text": [{"text": {
                    "content": route_info[:2000]
                }}]},
                "Timestamp": {"date": {
                    "start": datetime.now().isoformat()
                }}
            }
        )

        page_id = page["id"]

        # Now append rich blocks to the page
        client.blocks.children.append(
            block_id=page_id,
            children=[
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"type": "text", "text": {
                            "content": f"🚌 Trip Plan: {origin} → {destination}"
                        }}]
                    }
                },
                {
                    "object": "block",
                    "type": "callout",
                    "callout": {
                        "rich_text": [{"type": "text", "text": {
                            "content": "EZRide is 100% FREE — no fare, no ID required"
                        }}],
                        "icon": {"emoji": "✅"}
                    }
                },
                {
                    "object": "block",
                    "type": "heading_3",
                    "heading_3": {
                        "rich_text": [{"type": "text", "text": {
                            "content": "Route Details"
                        }}]
                    }
                },
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {
                            "content": route_info
                        }}]
                    }
                },
                {
                    "object": "block",
                    "type": "heading_3",
                    "heading_3": {
                        "rich_text": [{"type": "text", "text": {
                            "content": "Stops Along the Way"
                        }}]
                    }
                },
                *[{
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {
                            "content": stop
                        }}]
                    }
                } for stop in stops[:10]],
                {
                    "object": "block",
                    "type": "divider",
                    "divider": {}
                },
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {
                            "content": f"Generated by EZRide Intel on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}"
                        }, "annotations": {"italic": True, "color": "gray"}}]
                    }
                }
            ]
        )

        print(f"[Notion MCP] ✓ Trip plan page created: {page_id}")
        return page_id

    except Exception as e:
        print(f"ERROR in create_trip_plan: {e}")
        return None


def search_notion(query: str):
    """Search across entire Notion workspace"""
    try:
        print(f"[Notion MCP] → Searching Notion for: '{query}'...")
        response = client.search(
            **{
                "query": query,
                "filter": {"property": "object", "value": "page"},
                "page_size": 5
            }
        )
        results = []
        for page in response.get("results", []):
            props = page.get("properties", {})
            # Try to get title from any title property
            title = ""
            for prop_name, prop_val in props.items():
                if prop_val.get("type") == "title":
                    title_arr = prop_val.get("title", [])
                    if title_arr:
                        title = title_arr[0].get("text", {}).get("content", "")
                        break
            if title:
                results.append({
                    "title": title,
                    "url": page.get("url", ""),
                    "id": page.get("id", "")
                })
        print(f"[Notion MCP] ✓ Found {len(results)} results")
        return results
    except Exception as e:
        print(f"ERROR in search_notion: {e}")
        return []


def log_query(user_question: str, ai_answer: str) -> bool:
    db_id = os.getenv("NOTION_QUERY_LOG_DB_ID")
    if not db_id:
        print("[Notion MCP] Error: NOTION_QUERY_LOG_DB_ID is not set.")
        return False
    print(f"[Notion MCP] → Querying {_db_label(db_id)}...")
    try:
        client.pages.create(
            parent={"database_id": db_id},
            properties={
                "Question": {
                    "title": [{"text": {"content": user_question}}],
                },
                "Answer": {
                    "rich_text": [{"text": {"content": ai_answer}}],
                },
                "Timestamp": {
                    "date": {"start": datetime.now().isoformat()},
                },
            },
        )
        print("[Notion MCP] ✓ Retrieved 1 results")
        return True
    except Exception as e:
        print(f"[Notion MCP] Error logging query: {e}")
        return False
