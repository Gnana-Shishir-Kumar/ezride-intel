# ezride-intel

Scaffolded Python project for EzRide intelligence workflows.

## Project Structure

```
ezride-intel/
  main.py
  agent.py
  notion_tools.py
  ingest.py
  data/
    stops.json
    routes.json
  .env
  requirements.txt
  README.md
```

## Install Instructions

1. Navigate to the project folder:
   - `cd ezride-intel`
2. Create a virtual environment:
   - Windows (PowerShell): `python -m venv .venv`
   - macOS/Linux: `python3 -m venv .venv`
3. Activate the virtual environment:
   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
4. Install dependencies:
   - `pip install -r requirements.txt`
5. Fill in your environment variables in `.env`.
