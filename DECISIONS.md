# Design decisions

The spec leaves these points open. Each one lists the choice made and why.

## Tie-breaking
The round-2 vote decides the Decision Maker. A tie is broken by a random draw among the tied players, and the results screen says "tie broken by random draw".
**Why:** it is simple and unbiased, and nobody gets an advantage from a rule they were never told about.

## Round feedback
Round 2 starts with the anonymous round-1 vote counts (e.g. A: 2, B: 1, C: 0). It does not show who voted for whom.
**Why:** it gives round 2 something to react to, so the second round adds something, without exposing individual votes.

## AI behavior
A rule-based agent with no LLM. Each round it posts 2–3 short, casual messages from template pools. It starts typing at a random point in the first 60% of the chat, and each message takes a short pause plus typing time for its length (3–5 characters per second). It sometimes answers when its label is mentioned. It votes after a 2–8s "thinking" delay: in round 1 for a random other player; in round 2 for the round-1 leader 70% of the time (random leader if tied), otherwise for the player who is neither the leader nor itself.
**Why:** it needs no API key or network, so one-command Docker always works. Typing-time delays and not always following the leader keep its timing and votes from standing out, which helps keep the condition blind. `backend/app/ai_agent.py` is the one place to swap in an LLM later.

## AI join delay
Each AI player joins the waiting room after its own random delay (5–30s from session creation). The waiting room shows only "joined X of 3 players", never how many humans are needed.
**Why:** if AIs joined at once, the 1-human condition would always start instantly, and a humans-needed count would reveal the condition. Either one would break the blind test.

## Disconnects
In the waiting room, a disconnect frees the slot if the player has not reconnected within 10 seconds (so a page reload keeps the seat). Once the session has started, the slot is kept, timers keep running, and missing votes count as abstentions. The player's token is kept in `sessionStorage`, so a reload reconnects and receives the current state.
**Why:** a timer-driven flow means one dropped player can never block the others. Using `sessionStorage` instead of `localStorage` also lets several tabs of one browser act as separate humans when testing.

## Player labels
Every player, human or AI, gets a random label (A, B or C) from the ones still free at the moment they join.
**Why:** if the AI's label were fixed and humans took the lowest free label, a human's own label could reveal which one is the AI. Labels in join order would make Player A always human, since a session only starts when a human joins.

## Voting
Every player votes once per round, for any of the 3 players, including themselves. A vote is final and can't be changed. A missing vote counts as an abstention. The deciding round comes from `config.yml` (the last round); if nobody votes in it, it's a 3-way tie.
**Why:** the spec says to vote for "one of the 3 participants", which includes yourself. One final vote per round keeps the data clean and the rules simple.