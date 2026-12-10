# CLAUDE.md

A 3-participant human-AI group decision experiment: players chat in 2 timed rounds, vote after each one, and elect a Decision Maker.
- Requirements: [REQUIREMENTS.md](REQUIREMENTS.md)
- Design decisions: [DECISIONS.md](DECISIONS.md)
- Original spec: docs/spec.md (gitignored)

## Stack
- Backend: Python, FastAPI (REST + WebSocket), SQLAlchemy async + asyncpg
- Frontend: React (JavaScript, not TypeScript) with Vite, served by nginx
- Database: PostgreSQL
- Run: `docker compose up --build` (one command starts everything)
- Config: `config.yml` (rounds, timers, and whether each of the 3 slots is `human` or `ai`)

## File layout
```
CLAUDE.md, DECISIONS.md   project rules + design decisions
docker-compose.yml        db (postgres:16), backend, frontend
config.yml                mounted read-only into backend
README.md                 run, switch conditions, design decisions
ai_prompts.md             AI usage log
backend/
  Dockerfile, requirements.txt
  app/main.py             FastAPI app, REST + WS routes, create tables on startup
  app/config.py           load + validate config.yml (3 slots, >=1 human)
  app/db.py               SQLAlchemy models + async engine
  app/session.py          SessionRunner: state machine + timers (one asyncio task per session)
  app/ai_agent.py         rule-based AI player (join, chat, vote)
  app/tally.py            vote counting + tie-break (pure, unit-tested)
  tests/test_config.py, tests/test_tally.py
frontend/
  Dockerfile              multi-stage: vite build -> nginx (proxies /api and /ws to backend)
  nginx.conf, package.json, vite.config.js, index.html
  src/main.jsx, App.jsx   join, open WS, render by status
  src/styles.css          styles for the round-1 banner and results screen
  src/components/         WaitingRoom.jsx, ChatRound.jsx, Countdown.jsx, VotePanel.jsx,
                          RoundFeedback.jsx, Results.jsx
```

## Rules
1. **Keep it simple.** This is a ~4-hour project. Choose the smallest thing that works: no extra layers, abstractions or features beyond REQUIREMENTS.md.
2. **Ask the user before adding any dependency**, backend or frontend, including dev tools.
3. **Never send whether a player is human or AI to the client.** That means no `kind` field, no humans-needed count, and no label, message or timing that gives it away. The waiting room shows only "joined X of 3 players".
