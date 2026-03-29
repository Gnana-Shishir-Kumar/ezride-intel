# 🚌 EZRide Intel — Boston's Hidden Free Bus, Powered by Notion MCP

> Most people in Boston don't know that a completely free public
> shuttle has been running since 2002 — open to everyone, no fare,
> no ID required. EZRide Intel makes it discoverable using AI + Notion MCP.

## What It Does

EZRide Intel is an AI-powered transit assistant for the EZRide shuttle
in Boston/Cambridge. It uses **Notion as the sole database layer** —
no external DB, no Firebase, no local files at runtime. Every read,
write, and analytics query goes through Notion MCP.

### Features

- 🤖 **AI Chat Assistant** — answers questions about routes, stops,
  schedules powered by Gemini + Notion RAG pipeline
- 📊 **Analytics Dashboard** — historical ridership 2015-2025 with
  Chart.js, data sourced from Notion Analytics DB
- ⚠️ **Live Alert Management** — active stop closures, resolvable
  via `pages.update` that updates Notion in real time
- 🗺️ **Trip Planner** — saves formatted trip plans to Notion as
  rich pages using `blocks.children.append`
- 🔍 **Global Search** — searches all EZRide databases via Notion `search` API
- 🕐 **Recent Searches** — sidebar pulls live from Notion Query Log DB

## Architecture

```text
Charles River TMA data
↓ 
ingest.py (one-time seed) 
↓ 
Notion Workspace (5 databases)
├── Routes DB — 4 service pattern 
├── Stops DB — 16 stops with neighborhoods 
├── Alerts DB — active closures (resolvable) 
├── Query Log DB — every Q&A logged 
└── Analytics DB — ridership 2015-2025 
↕ 
agent.py → Gemini 2.5 Flash → logs back to Notion 
↓
Flask web app (localhost:5000)
```

## Notion MCP Tools Used

| Tool | How it's used |
|---|---|
| `databases.query` | RAG pipeline — fetches routes, stops, alerts, analytics as AI context |
| `pages.create` | Seeds all data + logs every Q&A to Query Log DB |
| `pages.update` | Resolves active alerts in real time |
| `blocks.children.append` | Creates rich trip plan pages in Notion |
| `search` | Global search across all EZRide databases |

## Setup

### Prerequisites

- Python 3.11+
- Notion account with API integration
- Google Gemini API key

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/ezride-intel
cd ezride-intel
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### Configure `.env`

Create a `.env` file with:

```
NOTION_TOKEN=secret_xxxxxxxxxxxx
GEMINI_API_KEY=xxxxxxxxxxxx
NOTION_ROUTES_DB_ID=xxxxxxxxxxxx
NOTION_STOPS_DB_ID=xxxxxxxxxxxx
NOTION_ALERTS_DB_ID=xxxxxxxxxxxx
NOTION_QUERY_LOG_DB_ID=xxxxxxxxxxxx
NOTION_ANALYTICS_DB_ID=xxxxxxxxxxxx
```

### Notion Database Setup

Create these 5 databases in Notion and connect your integration:

| Database | Key Properties |
|---|---|
| Routes | Name (title), Direction (select), Days Active, Start Time, End Time, Stops List, Fare |
| Stops | Stop Name (title), Neighborhood, Routes, Notes |
| Alerts | Name (title), Alert Message, Direction, Status (select) |
| Query Log | Question (title), Answer, Timestamp (date) |
| Analytics | Year (title), Annual Riders (#), Daily Average (#), Weekday Average (#), Weekend Average (#), Top Stop, Notes |

### Seed Data & Run

```bash
# Populate all Notion databases
python ingest.py

# Start the web app
python main.py
```

Open `http://localhost:5000`

## Tech Stack

- **Backend**: Python + Flask
- **AI**: Google Gemini 2.5 Flash
- **Database**: Notion (notion-client SDK)
- **Frontend**: HTML + CSS + JavaScript + Chart.js
- **Pattern**: RAG — Notion as live context window

## Data Sources

Route and stop data from [Charles River TMA](https://charlesrivertma.org).
Ridership anchor points from official statements:

- 2012 daily average: 2,500 riders (Wikipedia)
- Pre-COVID annual: ~500,000 riders (Streetsblog Massachusetts)

## Submission

Built for the [DEV.to × MLH × Notion MCP Challenge](https://dev.to/challenges/notion-2026-03-04)

After Cursor updates the README, run:

```bash
git add README.md
git commit -m "Update README with full project documentation"
git push
```
