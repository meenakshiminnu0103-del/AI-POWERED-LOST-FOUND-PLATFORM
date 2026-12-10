# FindIt — Smart AI-Powered Lost & Found Platform

**FindIt** is a full-stack intelligent Lost & Found platform built for colleges, universities, offices, shopping centres, and large events. It pairs a **React + TypeScript + Tailwind CSS + Recharts** frontend with a **FastAPI + LangGraph 6-Agent AI** backend and complete **Supabase PostgreSQL (15 tables + RLS + Storage + Edge Functions)** configuration.

---

## Key Capabilities

- **Multi-Agent AI Coordinator (`backend/workflows/coordinator.py`)**: Orchestrates six specialised LangGraph agents:
  1. **Image Analysis Agent** (`image_agent.py`): Visual tags, dominant colours, visible brands, and visual similarity vectors (OpenAI Vision when `OPENAI_API_KEY` is configured; clearly labelled Demo Mode otherwise).
  2. **Description Analysis Agent** (`description_agent.py`): Semantic text embeddings & synonym-aware matching (`"Black backpack"` ↔ `"Black school bag"`).
  3. **Location & Time Matching Agent** (`location_time_agent.py`): Campus zone proximity and temporal compatibility scoring.
  4. **Item Matching Agent** (`matching_agent.py`): Configurable weighted fusion with confidence bands (`90–100% Very Strong`, `75–89% Strong`, `50–74% Possible`, `<50% Low Priority`). Scores are prioritisation estimates only and never proof of ownership.
  5. **Ownership Verification Agent** (`ownership_agent.py`): Generates private verification questions from protected item details, limits attempts (max 3), flags inconsistencies, and requires human confirmation before release.
  6. **Notification & Recovery Agent** (`notification_agent.py`): Real-time Server-Sent Events (SSE) notifications, appointment scheduling, handover codes, and admin escalation.
- **Security & Privacy**: Private identifying details, email addresses, phone numbers, and ID card numbers are stripped from public browse endpoints and never exposed to unauthorised users.
- **Admin & Analytics Panel**: Recharts Bar, Pie, and Line charts, CSV export, user moderation, verification queue, AI agent execution logs, and configurable matching weights.

---

## Quick Start (Local Full-Stack)

### 1. Configure Environment
```bash
cp .env.example .env
# Optional: Add OPENAI_API_KEY in .env for live OpenAI Vision & Embeddings.
# Leave blank to run in clearly labelled Northbridge University Demo Mode.
```

### 2. Start Backend API (Port 8000)
```bash
python -m uvicorn backend.main:app --reload --port 8000
```

### 3. Start Frontend Dev Server (Port 5173)
```bash
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## College Campus Demo Accounts (`Demo@1234`)

| Role | Email | Capabilities |
|---|---|---|
| **User (Lost Reporter)** | `student@northbridge.edu` | Report lost items, view AI matches, verify ownership, schedule recovery |
| **User (Found Reporter)** | `finder@northbridge.edu` | Report found items with protected verification details |
| **Organisation Staff** | `staff@northbridge.edu` | Review verification claims, coordinate handovers, confirm recovery |
| **Administrator** | `admin@northbridge.edu` | Full user/report moderation, AI agent logs, matching weights, analytics & CSV export |

---

## Documentation
- [Database Setup Guide (Supabase 15 Tables, RLS & Storage)](./docs/DATABASE_SETUP.md)
- [API, OpenAI & GitHub Setup Guide](./docs/API_AND_GITHUB_GUIDE.md)
