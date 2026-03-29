# EZRide Intel — Flask web API and static UI shell.

import os

import agent
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from notion_client import Client

load_dotenv()

app = Flask(__name__)
CORS(app)
notion = Client(auth=os.getenv("NOTION_TOKEN"))


def _query_all_analytics_pages(database_id: str) -> list:
    results = []
    start_cursor = None
    if hasattr(notion.databases, "query"):
        while True:
            kwargs = {"database_id": database_id, "page_size": 100}
            if start_cursor:
                kwargs["start_cursor"] = start_cursor
            resp = notion.databases.query(**kwargs)
            results.extend(resp.get("results", []))
            if not resp.get("has_more"):
                break
            start_cursor = resp.get("next_cursor")
        return results

    db = notion.databases.retrieve(database_id=database_id)
    sources = db.get("data_sources") or []
    if not sources:
        return []
    data_source_id = (sources[0] or {}).get("id", "")
    if not data_source_id:
        return []
    while True:
        kwargs = {"data_source_id": data_source_id, "page_size": 100}
        if start_cursor:
            kwargs["start_cursor"] = start_cursor
        resp = notion.data_sources.query(**kwargs)
        results.extend(resp.get("results", []))
        if not resp.get("has_more"):
            break
        start_cursor = resp.get("next_cursor")
    return results


def _title_text(props: dict, key: str) -> str:
    rows = (props.get(key, {}) or {}).get("title", [{}])
    first = rows[0] if rows else {}
    return (
        ((first.get("text") or {}).get("content"))
        or first.get("plain_text")
        or ""
    )


def _rich_text(props: dict, key: str) -> str:
    rows = (props.get(key, {}) or {}).get("rich_text", [{}])
    first = rows[0] if rows else {}
    return (
        ((first.get("text") or {}).get("content"))
        or first.get("plain_text")
        or ""
    )


def _number_val(props: dict, key: str) -> int:
    value = (props.get(key, {}) or {}).get("number")
    if value is None:
        return 0
    return int(value)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/recent-queries")
def recent_queries():
    try:
        from notion_tools import get_recent_queries
        queries = get_recent_queries()
        print(f"[/recent-queries] Returning {len(queries)} queries: {queries}")
        return jsonify({"queries": queries})
    except Exception as e:
        print(f"[/recent-queries] ERROR: {e}")
        return jsonify({"queries": [], "error": str(e)})


@app.route("/alerts")
def get_alerts():
    from notion_tools import get_alerts_with_ids
    alerts = get_alerts_with_ids()
    return jsonify({"alerts": alerts})


@app.route("/resolve-alert", methods=["POST"])
def resolve_alert_route():
    from notion_tools import resolve_alert
    data = request.get_json()
    page_id = data.get("page_id")
    if not page_id:
        return jsonify({"error": "no page_id"}), 400
    success = resolve_alert(page_id)
    return jsonify({"success": success})


@app.route("/plan-trip", methods=["POST"])
def plan_trip():
    from notion_tools import create_trip_plan, get_all_stops
    data = request.get_json()
    origin = data.get("origin", "")
    destination = data.get("destination", "")

    stops = get_all_stops()
    stop_names = [s["stop_name"] for s in stops]
    route_info = f"Take EZRide from {origin} to {destination}. Service runs Mon-Fri 6am-8pm, weekends 9am-9pm. Completely free, no ID needed."

    page_id = create_trip_plan(origin, destination,
                                route_info, stop_names)
    if page_id:
        return jsonify({"success": True, "page_id": page_id,
                       "message": "Trip plan saved to Notion!"})
    return jsonify({"success": False})


@app.route("/search-notion")
def search_notion_route():
    from notion_tools import search_notion
    query = request.args.get("q", "")
    if not query:
        return jsonify({"results": []})
    results = search_notion(query)
    return jsonify({"results": results})


@app.route("/analytics-data")
def analytics_data():
    db_id = os.getenv("NOTION_ANALYTICS_DB_ID")
    if not db_id:
        return jsonify({"yearly": [], "status": "error", "error": "NOTION_ANALYTICS_DB_ID missing"}), 500
    try:
        pages = _query_all_analytics_pages(db_id)
        yearly = []
        for page in pages:
            props = page.get("properties", {})
            row = {
                "year": _title_text(props, "Year"),
                "annual": _number_val(props, "Annual Riders"),
                "daily": _number_val(props, "Daily Average"),
                "weekday": _number_val(props, "Weekday Avg"),
                "weekend": _number_val(props, "Weekend Avg"),
                "notes": _rich_text(props, "Notes"),
            }
            yearly.append(row)
        yearly.sort(key=lambda x: x.get("year", ""))
        return jsonify({"yearly": yearly})
    except Exception as e:
        return jsonify({"yearly": [], "status": "error", "error": str(e)}), 500


@app.route("/ask", methods=["POST"])
def ask():
    try:
        body = request.get_json(silent=True)
        if not body or not isinstance(body.get("question"), str):
            return jsonify(
                {
                    "error": 'Expected JSON body: {"question": "..."}',
                    "status": "error",
                }
            ), 400
        question = body["question"].strip()
        if not question:
            return jsonify(
                {"error": "Question must not be empty.", "status": "error"}
            ), 400
        answer_text = agent.answer(question)
        return jsonify({"answer": answer_text, "status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e), "status": "error"}), 500


if __name__ == "__main__":
    print("EZRide Intel running at http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
