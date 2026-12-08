# Ei Workspace — Ajwine Ticketing & Apps Directory

Modern, zero-flicker web application (Starlette + Uvicorn + Modular ES6 SPA) unifying two enterprise products on a single clean interface:

1. **Ei Ajwine Workspace (`/`)** — Request intake with 1-click templates & mandatory SLA-guided deadlines, instant Ticket ID search (`Cmd/Ctrl + K`), live ticking deadline countdown timers, active task work stopwatch, **Accept / Propose New Deadline** negotiation workflow, drag-and-drop Kanban Work Board, dedicated Backlog & Chronological Deadline Schedule, Team Capacity & Smart Workload Rebalancer, Velocity Analytics, Standup Markdown Generator, Personal Workspace (Handover & Zoho Mail linking), and Admin Console.
2. **Ei Apps & Guides (`/app&guide`)** — Enterprise launchpad for all 17 live Ei applications, executive dashboards, school portals, step-by-step operating manuals, interactive onboarding checklists, and task-to-platform Tool Finder.

## Quick Start

```bash
cd /Users/vijeta/Documents/ticket/Ticket-and-dashboard
/Users/vijeta/Documents/ticket/.venv/bin/python app.py --port 8508
```

Then open:
- **Ajwine Workspace**: `http://localhost:8508/`
- **Ei Apps & Guides**: `http://localhost:8508/app&guide`

## Project Structure

- `app.py` — Starlette + Uvicorn ASGI entrypoint (defaults to port `8508`)
- `api_routes.py` — REST API endpoints for tickets, deadlines, subtasks, time logs, comments, handovers, capacity rebalancer, auth, and admin governance
- `storage.py` — MongoDB + local JSON persistence, async GitHub backup, Zoho SMTP multi-user mail engine, Ticket ID & synonym search engine, and deadline normalization
- `config.py` — Canonical brand tokens, org taxonomy, priorities & SLAs, templates, and reference seed cases
- `guide_data.py` — Interactive tour steps, section guides, RBAC matrix, and Tool Finder scenarios
- `templates/index.html` — Unified SPA shell
- `static/css/app.css` — Executive Light & Obsidian Dark design system
- `static/js/` — Modular ES6 views (`main.js`, `utils.js`, `icons.js`, `drawer.js`, `views_ajwine_core.js`, `views_ajwine_team.js`, `views_apps.js`)
