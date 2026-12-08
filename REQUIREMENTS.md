# Requirements

Source: [docs/spec.md](docs/spec.md)

## Functional

| ID | Requirement |
|----|-------------|
| FR-01 | Each session has exactly 3 participants, which may be humans or AI agents. |
| FR-02 | Participants are shown only by neutral identifiers (Player A, Player B, Player C). |
| FR-03 | Participants cannot tell whether the others are humans or AI agents (blind condition). |
| FR-04 | Human participants wait in a waiting room until all human slots for the session are filled. |
| FR-05 | The experiment starts automatically once all human slots are filled. |
| FR-06 | The experiment runs 2 rounds of real-time text discussion, about 1 minute each. |
| FR-07 | At the end of each round, every participant votes for one of the 3 participants. |
| FR-08 | AI agents take part in the discussion. |
| FR-09 | After voting ends, the final results and the selected Decision Maker are shown to all participants. |
| FR-10 | Experiment parameters and participant types (`human` / `ai`) are read from `config.yml`. |
| FR-11 | `config.yml` supports the 3 conditions without code changes: 3 humans; 2 humans + 1 AI; 1 human + 2 AI. |

## Non-functional

| ID | Requirement |
|----|-------------|
| NFR-01 | Frontend is built with React. |
| NFR-02 | Backend is built with Python and FastAPI. |
| NFR-03 | Data is stored in MongoDB or PostgreSQL. |
| NFR-04 | The whole application is Dockerized and starts locally with a single command. |
| NFR-05 | Build effort stays within about 4 hours. |
| NFR-06 | Code, `config.yml` and Docker setup live in a public GitHub repository. |
| NFR-07 | `README.md` explains how to run the app, how to switch configurations, and key design decisions and trade-offs. |
| NFR-08 | The README documents the choices for intermediate round feedback, tie-breaking and AI agent behavior. |
| NFR-09 | The repository has an AI usage log with all prompts and the exact models and tools used. |
