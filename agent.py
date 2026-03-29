# EZRide assistant — Gemini + Notion context.

import os

import google.generativeai as genai
from dotenv import load_dotenv

from notion_tools import (
    get_active_alerts,
    get_all_routes,
    get_all_stops,
    get_analytics,
    log_query,
)

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

_SYSTEM_PROMPT = """You are an EZRide transit assistant for Boston/Cambridge.
EZRide is 100% FREE and open to EVERYONE — no ID, no fare.
Answer ONLY using the provided Notion data.
Be concise and friendly. Always mention active alerts
if they affect the user's question.
You also have access to historical ridership data by year.
Use it to answer questions about ridership trends, COVID
impact, annual passengers, and year-over-year comparisons."""

_MODEL_NAME = "gemini-2.5-flash"

def answer(user_question: str) -> str:
    print("[Agent] Step 1 — Fetching context from Notion…")
    routes = get_all_routes()
    print(f"DEBUG ROUTES: {routes}")
    stops = get_all_stops()
    print(f"DEBUG STOPS: {stops}")
    alerts = get_active_alerts()
    print(f"DEBUG ALERTS: {alerts}")
    print(f"[Notion MCP] → Fetching Analytics DB...")
    analytics = get_analytics()
    print("[Agent] Step 1 — Done (routes, alerts, nearby stops).")

    print("[Agent] Step 2 — Building context string…")
    context = f"""
    EZRIDE ROUTES: {routes}
    ALL STOPS: {stops}
    ACTIVE ALERTS: {alerts}
    HISTORICAL RIDERSHIP DATA (2015-2025): {analytics}
    """
    print(f"DEBUG CONTEXT: {context}")
    print("[Agent] Step 2 — Done.")

    print("[Agent] Step 3 — Calling Gemini (gemini-2.5-flash)…")
    model = genai.GenerativeModel(
        _MODEL_NAME,
        system_instruction=_SYSTEM_PROMPT,
    )
    user_message = f"{context}\n\nUser question: {user_question}"
    try:
        response = model.generate_content(user_message)
        response_text = (response.text or "").strip()
        if not response_text:
            response_text = (
                "I could not generate a reply from the model. "
                "Check your API key and try again."
            )
    except Exception as e:
        response_text = f"Gemini error: {e}"
    print("[Agent] Step 3 — Done.")

    print("[Agent] Step 4 — Logging Q&A to Notion…")
    log_query(user_question, response_text)
    print("[Agent] Step 4 — Done.")

    print("[Agent] Step 5 — Returning answer.")
    return response_text


if __name__ == "__main__":
    print("=== Testing Analytics DB Connection ===")
    from notion_tools import get_analytics
    analytics = get_analytics()
    print(f"Records returned: {len(analytics)}")
    if analytics:
        print("First record:", analytics[0])
        print("Last record:", analytics[-1])
    else:
        print("ERROR: No analytics data returned — check NOTION_ANALYTICS_DB_ID and connection")
    
    print("\n=== Testing Routes DB ===")
    from notion_tools import get_all_routes
    routes = get_all_routes()
    print(f"Routes returned: {len(routes)}")
    if routes:
        print("First route:", routes[0])
    
    print("\n=== Testing Stops DB ===")
    from notion_tools import get_all_stops
    stops = get_all_stops()
    print(f"Stops returned: {len(stops)}")
    if stops:
        print("First stop:", stops[0])
