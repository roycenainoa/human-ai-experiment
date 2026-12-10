# Human-AI Group Decision Experiment

Three participants chat for 2 timed rounds, vote after each one, and elect a Decision Maker.
Each participant can be a human or a rule-based AI, and nobody is told which is which.

## Run

Needs Docker. From the project root:

```
docker compose up --build
```

Open http://localhost:8080. To act as several humans, use one browser tab per player (each tab gets its own seat).

To stop Docker:

```
docker compose down
```
or 
```
docker compose down -v
```
`-v` wipes the database, so the next start begins empty.

## Switch conditions

Edit `participants` in [config.yml](config.yml). It needs exactly 3 entries and at least one `human`:

| Condition | `participants` |
|---|---|
| 3 humans | `[human, human, human]` |
| 2 humans + 1 AI | `[human, human, ai]` |
| 1 human + 2 AI | `[human, ai, ai]` |

Then restart the backend. The config is read at startup, and the change applies to new sessions.

```
docker compose restart backend
```

`rounds`, `chat_seconds` and `vote_seconds` are set in the same file. Chat and vote phases must be at least 5 seconds long.

## Tests

```
docker compose run --rm --no-deps backend python -m pytest
```

These tests cover config validation and vote counting/tie-breaking. They don't need the database.

## Design summary

Full reasoning is in [DECISIONS.md](DECISIONS.md).

- **Stack:** FastAPI (REST + WebSocket), PostgreSQL, and React built with Vite and served by nginx.
- **Session runner:** one runner per session controls the timers and pushes each phase to the players. Every message and vote is also saved to Postgres.
- **Blind condition:**
  - Players appear only as Player A/B/C, and each player draws a random label when they join.
  - The server never sends whether a player is human or AI.
  - The waiting room only shows "joined X of 3".
  - Each AI joins 5–30 s after the session is created, so the AI conditions don't start instantly.
- **Round feedback:** round 2 opens with the anonymous round-1 vote counts.
- **Voting:** one final vote per round, and voting for yourself is allowed. A missing vote counts as an abstention.
- **Decision Maker:** decided by the last round's vote. A tie is broken by a random draw, and the results screen says so.
- **AI player:** rule-based, with no LLM or API key. It posts 2–3 short template messages per round, with human-like typing delays, and sometimes replies when its label is mentioned. It votes after a short delay. In round 1 it picks another player at random; in later rounds it usually votes for the previous leader. To swap in an LLM, change only [backend/app/ai_agent.py](backend/app/ai_agent.py).
- **Disconnects:** a reload keeps your seat. In the waiting room, a seat is freed if its player is gone for 10 s. Once the session has started, timers keep running, so one player can't block the others.

## Known limitations and trade-offs

- **Sessions in memory:** live sessions exist only in the one backend process. A backend restart ends any running sessions, and their database rows stay unfinished.
- **Simple AI:** the AI is template-based and English-only. It only reacts when its own label is mentioned and doesn't follow the conversation, so an attentive participant may spot it. Next step: an LLM behind `ai_agent.py`.
- **Token in the URL:** the seat token is sent in the WebSocket URL, so it appears in server logs. In production it would be sent in the first WebSocket message instead.
- **Timing differences:**
  - The 3-human condition waits as long as it takes for humans to arrive, while the AI conditions fill within 30 s.
  - A vote phase ends early once everyone has voted. With AIs it usually ends within a few seconds of the last human vote.
- **Connections:** if the connection drops, the player must reload the page. There is no automatic reconnect.
- **No access control:** there is no login or chat rate limit, which assumes a supervised lab setting.
- **Spec not included:** the original spec (`docs/spec.md`) is not in the repository.

## More

- Requirements: [REQUIREMENTS.md](REQUIREMENTS.md)
- Design decisions: [DECISIONS.md](DECISIONS.md)
- AI usage log (prompts, models, tools): [ai_prompts.md](ai_prompts.md)
  - Built with Claude Code (Claude Opus 5.5).

## Time spent

About 3 h 6 min (186 min) across 11 work packages, against a 225-minute estimate. Breakdown on the [project board](https://github.com/users/roycenainoa/projects/5). The presentation was prepared separately and is not included in this time.
