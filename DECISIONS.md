# Design decisions

The spec leaves these points open. Each one lists the choice made and why.

## Tie-breaking
The round-2 vote decides the Decision Maker. A tie is broken by a random draw among the tied players, and the results screen says "tie broken by random draw".
**Why:** it is simple and unbiased, and nobody gets an advantage from a rule they were never told about.

## Round feedback
Round 2 starts with the anonymous round-1 vote counts (e.g. A: 2, B: 1, C: 0). It does not show who voted for whom.
**Why:** it gives round 2 something to react to, so the second round adds something, without exposing individual votes.

## AI behavior
A rule-based agent with no LLM. Each round it posts 2–3 short, casual messages from template pools, at random delays of 5–45s, and sometimes answers when its label is mentioned. It votes after a 2–8s "thinking" delay: in round 1 for a random other player, in round 2 for the round-1 leader (random if tied).
**Why:** it needs no API key or network, so one-command Docker always works. The human-like timing helps keep the condition blind. `backend/app/ai_agent.py` is the one place to swap in an LLM later.

## AI join delay
Each AI player joins the waiting room after its own random delay (5–30s from session creation). The waiting room shows only "joined X of 3 players", never how many humans are needed.
**Why:** if AIs joined at once, the 1-human condition would always start instantly, and a humans-needed count would reveal the condition. Either one would break the blind test.

## Disconnects
In the waiting room, a disconnect frees the slot if the player has not reconnected within 10 seconds (so a page reload keeps the seat). Once the session has started, the slot is kept, timers keep running, and missing votes count as abstentions. The player's token is kept in `sessionStorage`, so a reload reconnects and receives the current state.
**Why:** a timer-driven flow means one dropped player can never block the others. Using `sessionStorage` instead of `localStorage` also lets several tabs of one browser act as separate humans when testing.
