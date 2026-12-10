# AI Usage Log

## Tools and models
- Claude Code (Claude for Windows desktop app) version 18.35363.2 (46c892)
- Model: Claude Opus 5.5

## Claude Code prompts

### Prompt 0.1 (requirements)
Read docs/spec.md. Turn it into REQUIREMENTS.md: a short table of functional (FR-01...) and non-functional (NFR-01...) requirements, one line each, using only what the spec asks for. Don't write any code.

Result: created REQUIREMENTS.md (FR-01 to FR-11, NFR-01 to NFR-09).

### Prompt 0.2 (plan)
Plan the app from REQUIREMENTS.md, no code yet: files, data model, endpoints, WebSocket messages, and the session states from waiting room to results. For tie-breaking, round feedback, AI behavior and disconnects, suggest one option each with a short reason. Keep it small. Stack: FastAPI, React (JS), Postgres, docker compose.

### Prompt 0.3 (plan correction + CLAUDE.md, DECISIONS.md)
In your plan, the AI players are added right away. So when a human enters a waiting room with two AIs, the game starts instantly. That makes the 1-human condition always start instantly, which is a hint that the others are AI and defeats the purpose of the blind test. Please add a random join delay for each AI player. Also, the waiting room shouldn't show how many humans are needed, since that also gives away the condition. Show joined out of 3 players instead.

Also, please create CLAUDE.md and DECISIONS.md. CLAUDE.md should have the stack, the file layout from your plan, and these rules: keep it simple, ask me before adding any dependency, and never send whether a player is human or AI to the client. DECISIONS.md should list the decisions from your plan (tie-breaking, round feedback, AI behavior, disconnects, and this join delay), each with a short reason. Don't write any app code yet.

### Prompt 0.4 (approval)
Approved. I already fixed FR-08 myself, so don't change REQUIREMENTS.md.

### Prompt 1.1 (scaffold)
Take a look at CLAUDE.md for the file layout and stack. Then set up the backend with FastAPI, the frontend with React, and Postgres in docker compose. For now it's only a health check: the backend has to answer at /api/health, and the frontend shows a page that calls it and displays the result. No game logic yet. Afterwards, tell me how to run it.

### Prompt 1.1a (dependency approval)
Claude Code asked before adding dependencies (CLAUDE.md rule). 
- My answer: "Yes, add these" (fastapi, uvicorn, react, react-dom, vite only; DB driver deferred to WP3).

### Prompt 1.2 (.gitignore fix)
Yes, rewrite .gitignore as UTF-8 and include docs/spec.md, node_modules/, dist/, .venv/, __pycache__/ and .env.

### Prompt 2.1
Write pytest tests for loading and validating config.yml. Only tests, no implementation yet. The tests should check that the config loads the rounds, chat time, vote time and participants, and that all 3 conditions are valid: 3 humans, 2 humans plus 1 AI, and 1 human plus 2 AI. Invalid configs should be rejected: not exactly 3 participants, an unknown type (something other than human or ai), or 0 humans. The tests should fail for now since nothing is implemented yet.

### Prompt 2.1a (dependency choice)
Claude asked where to put pytest (CLAUDE.md rule). 
- My answer: backend/requirements.txt, not a separate dev file, so tests run inside Docker with one command.

### Prompt 2.2 (Implementing tests)
good, add pyyaml and implement app/config.py so the tests pass, without changing the tests. Add a real config.yml in the project root, set to 2 humans plus 1 AI, and make sure the backend in docker compose can read it. Then run the tests and show me the results.

### Prompt 2.3 (Test adjustment for Docker)
I ran the tests in Docker and pytest collected 0 tests. It's because the backend Dockerfile only copies app/ and not tests/. Fix it so `docker compose exec backend python -m pytest` runs the tests. Only change the backend Dockerfile, nothing else.

### Prompt 3.1 (Adding the database layer)
Add the database layer from the plan in CLAUDE.md, with the 4 tables: sessions, participants, messages and votes. Create the tables when the backend starts, and make /api/health also check that the database connection works. No game logic yet.

### Prompt 3.1a (Database layer dependency choice)
Claude asks to add the dependencies for sqlalchemy[asyncio] and asyncpg
My answer: Yes, add them both

### Prompt 4.1 (join + waiting room)
Implement joining and the waiting room from the plan: POST /api/join and the WebSocket state message. AI players join after their own random delay of 5 to 30 seconds, and the waiting room shows "joined X of 3". The session starts when all 3 slots are filled. For now, just switch the status to round 1, with no chat yet. Add a basic waiting room screen in React.

I'll test it myself on the browser with the current config (2 humans + 1 AI):
- Tab 1 joins and waits, showing joined 1/3 or 2/3 depending on when the AI arrives.
- The AI joins after a random delay, not instantly.
- Tab 2 joins, and once all 3 have joined, both tabs switch to round 1.
- No message in the browser's devtools shows whether a player is human or AI.

Note: rewound and re-sent 4.1 with my own test steps.

### Prompt 4.1a (WebSocket dependency)
Claude asked to add a WebSocket library for uvicorn (CLAUDE.md rule).
My answer: Yes, add websockets only, not the full uvicorn[standard].

### Prompt 4.2 (Label fixing, assign random labels for players)
I made 2 runs. In the first, my first tab got label A, and my second tab got C while the waiting room showed 2 of 3 players, so B had to be the AI. In the second run, I restarted Docker and joined with one tab: it showed 1 of 3 players but my label was B, so A had to be the AI, and the AI joined a few seconds later. This is a blindness leak: if humans get the lowest free label, a human's own label reveals which label is the AI. Fix: give every player, human or AI, a random label from the remaining labels at the moment they join. Only change the label assignment, nothing else.

### Prompt 5.1 (Chat round)
Add the chat for the round phase from the plan: chat messages in both directions over the WebSocket. Messages are only accepted while a round is running, trimmed, and at most 300 characters. Humans and AI use the same message format, but don't add any AI replies yet. Save each message to the database with its round. Add a simple chat box in React with the messages and an input.

Run these checks yourself, then I'll verify them with two tabs:
- Both tabs see each other's messages live.
- An empty or too-long message is rejected.
- Nothing in the chat messages shows whether a player is human or AI.
Flag any edge case these checks don't cover.

### Prompt 6.1 (tally tests, tests first)
Write pytest tests only, in backend/tests/test_tally.py, for a pure function in app/tally.py that picks the Decision Maker. Don't implement it yet.

Use the rules in DECISIONS.md: round 2 decides, a missing vote counts as an abstention, self-votes are allowed, and a tie is broken by a random draw among the tied players, with the result saying it was a tie. Cases: a clear winner, a 2-way tie, a 3-way tie, everyone abstains (treated as a 3-way tie), and a player voting for themselves. Make the randomness testable, for example by passing in a random generator, so tie tests are repeatable.

### Prompt 6.1a (correction: deciding round passed explicitly)
Change one thing before implementing. Don't use the highest round number present. Pass the deciding round in explicitly (the last round from config.yml), and if that round has no votes or is missing, treat it as everyone abstaining. Add a test where round 2 is missing entirely and round 1 has votes: it must be a 3-way tie, not a round-1 win. Dont implement it yet

### Prompt 6.2 (tally implementation)
You can implement app/tally.py, so the test pass. Don't change the tests themselves. And keep it to one short function with no database or WebSocket code.

### Prompt 6.3 (timed rounds, voting, results)
Build FR-06, FR-07 and FR-09 following REQUIREMENTS.md, DECISIONS.md and the session states in CLAUDE.md. Use pick_decision_maker from tally.py, with the deciding round from config.yml. AI players won't vote yet, so they abstain. Only a basic UI is needed: a countdown, vote buttons and a plain result line. We'll polish it in WP8.

Run these checks, then I'll verify them with 2 tabs:
- The countdown runs, and the vote buttons appear after the chat.
- A second vote in the same round is rejected.
- Round 2 starts with the round 1 vote counts shown.
- The result appears in both tabs, matches the votes, and is saved in the database.
- No message shows whether a player is human or AI.
Flag edge cases I miss here

### Prompt 7.1 (rule-based AI player)
Implement the rule-based AI player in ai_agent.py, following "AI behavior" in DECISIONS.md. No LLM, it must work offline. Chat: 2 to 3 short, casual messages per round from templates, at random delays, sometimes reacting when its label is mentioned. Voting: after its own random delay inside the vote phase; round 1 a random other player, round 2 the round 1 leader. AI messages go through the same post_chat path, so they look identical to human messages and nothing in DevTools marks them as AI.
Run these checks as well, then I'll verify them with 1 human + 2 AI. Also flag what i miss here:
- The AI players chat at varied times.
- The vote doesn't end the instant I click.
- The tally has all 3 votes.
- Nothing shows who is AI.

### Prompt 7.2 (fine-tuning AI behavior)
In round 2, each AI should follow the round-1 leader only most of the time, about 70%, so the votes aren't always unanimous. The delay before an AI message should scale with its length, like typing time. Only change ai_agent.py.

### Prompt 8.1 (styling UI, css)
Make the round 1 counts a clear banner at the top of round 2, and make a clean results screen with the Decision Maker in large text, the round 2 vote counts, and "tie broken by random draw" when it applies. Plain CSS only, no new dependencies.

I'll check the styling

### Prompt 9.1 (review, started fresh session)
Review the codebase against REQUIREMENTS.md, DECISIONS.md and CLAUDE.md. Look for bugs, anything that reveals who is AI (blindness leaks), missing input validation, and over-engineered or unused code. One line per finding with the file, the problem and a suggested fix, flagged as must fix, should fix or fine to leave. For now, just report your findings. Don't change anything yet.

### Prompt 9.2 (fixing blind leaks/found bugs)
From your review, fix these items:
1. spawn() hides exceptions: log them so a failed task doesn't freeze the session silently.
2. connect(): close the previous socket before replacing it.
3. ai_agent.py: if the AI's chosen line was already said while it was typing, drop the message instead of posting a new one instantly.
4. Vote counting is written twice: use one helper from tally.py in session.py.
5. Leader logic is written twice in ai_agent.py: keep one.
6. config.py: reject chat_seconds or vote_seconds below 5.
Rerun all tests in Docker and tell me the result.

### Prompt 10.1 (add README)
Create a short, plain README.md: how to run it with one command and the URL, how to switch the 3 conditions in config.yml (restart needed), how to run the tests, a short design summary linking DECISIONS.md, known limitations and trade-offs, links to REQUIREMENTS.md and ai_prompts.md, and a "Time spent" placeholder noting the presentation was prepared separately.
