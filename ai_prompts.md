# AI Usage Log

## Tools and models
- Claude Code (Claude for Windows desktop app) version 18.35363.2 (46c892)
- Model: Claude Opus 5.5

## Claude Code prompts

### Prompt 0.1 (REQUIREMENTS.md)
Read docs/spec.md. Turn it into REQUIREMENTS.md: a short table of functional (FR-01...) and non-functional (NFR-01...) requirements, one line each, using only what the spec asks for. Don't write any code.

Result: created REQUIREMENTS.md (FR-01 to FR-11, NFR-01 to NFR-09).

## Prompt 0.2 Creating Plan
Plan the app from REQUIREMENTS.md, no code yet: files, data model, endpoints, WebSocket messages, and the session states from waiting room to results. For tie-breaking, round feedback, AI behavior and disconnects, suggest one option each with a short reason. Keep it small. Stack: FastAPI, React (JS), Postgres, docker compose.

## Prompt 0.3 Revising Plan
In your plan, the AI players are added right away. So when a human enters a waiting room with two AIs, the game starts instantly. That makes the 1-human condition always start instantly, which is a hint that the others are AI and defeats the purpose of the blind test. Please add a random join delay for each AI player. Also, the waiting room shouldn't show how many humans are needed, since that also gives away the condition. Show joined out of 3 players instead.

Also, please create CLAUDE.md and DECISIONS.md. CLAUDE.md should have the stack, the file layout from your plan, and these rules: keep it simple, ask me before adding any dependency, and never send whether a player is human or AI to the client. DECISIONS.md should list the decisions from your plan (tie-breaking, round feedback, AI behavior, disconnects, and this join delay), each with a short reason. Don't write any app code yet.

## Prompt 0.4 Correction
I already fixed FR-08 myself, so don't change REQUIREMENTS.md

## Prompt 1.1 Scalffolding
Take a look at CLAUDE.md for the file layout and stack. Then set up the backend with FastAPI, the frontend with React, and Postgres in docker compose. For now it's only a health check: the backend has to answer at /api/health, and the frontend shows a page that calls it and displays the result. No game logic yet. Afterwards, tell me how to run it.

### Prompt 1.11
Claude Code asked before adding dependencies (CLAUDE.md rule). My answer: "Yes, add these" (fastapi, uvicorn, react, react-dom, vite only; DB driver deferred to WP3).

## Prompt 1.2 Fixes to 
Yes, rewrite .gitignore as UTF-8 and include docs/spec.md, node_modules/, dist/, .venv/, __pycache__/ and .env.