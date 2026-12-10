"""Live sessions: joining, the waiting room, timed rounds, votes and results.

Session states:
    waiting -> chat(1) -> vote(1) -> chat(2) [round-1 counts shown] -> vote(2) -> results

Live state (slots, sockets, timers) lives in memory in this one backend process.
Every change is also written to Postgres as the record of what happened.

Blind condition: state sent to clients never includes a slot's kind (human/ai)
or how many humans a session needs.
"""
import asyncio
import logging
import random
import uuid
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import update

from app.ai_agent import AIPlayer
from app.db import Message, Participant, SessionLocal, Vote
from app.db import Session as SessionRow
from app.tally import count_votes, pick_decision_maker

log = logging.getLogger(__name__)

LABELS = ("A", "B", "C")
AI_JOIN_DELAY = (5, 30)  # seconds after session creation, random per AI
RECONNECT_GRACE = 10  # seconds a waiting human may be without a socket before the slot is freed
MAX_MESSAGE_LENGTH = 300  # characters, after trimming


class Slot:
    def __init__(self, id, kind):
        self.id = id
        self.label = None  # drawn at random when the player joins, see take_label()
        self.kind = kind  # server-side only, never sent to clients
        self.token = None
        self.joined_at = None
        self.socket = None


class SessionRunner:
    def __init__(self, id, slots, config):
        self.id = id
        self.slots = slots
        self.config = config  # snapshot taken when the session was created
        self.status = "waiting"
        self.round = 0
        self.phase_ends = None  # event-loop time when the current chat/vote phase ends
        self.chat_log = []  # chat events already sent, replayed to a player who reconnects
        self.votes = {}  # {round: {voter_label: target_label}}; a missing voter abstained
        self.all_voted = asyncio.Event()
        self.results = None  # the `results` event, once the session has finished
        self.rng = random.Random()
        self._tasks = set()
        self.agents = [AIPlayer(self, s) for s in slots if s.kind == "ai"]

    # --- helpers ---------------------------------------------------------

    def spawn(self, coro):
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._task_done)

    def _task_done(self, task):
        self._tasks.discard(task)
        if not task.cancelled() and task.exception() is not None:
            log.error("Session %s: background task failed", self.id, exc_info=task.exception())

    def joined_count(self):
        return sum(s.joined_at is not None for s in self.slots)

    def open_human_slot(self):
        return next((s for s in self.slots if s.kind == "human" and s.joined_at is None), None)

    def slot_for_token(self, token):
        return next((s for s in self.slots if s.token is not None and s.token == token), None)

    def vote_counts(self, rnd):
        """{label: votes received} for one round. Anonymous: never says who voted for whom."""
        return count_votes(self.votes.get(rnd, {}), LABELS)

    def seconds_left(self):
        if self.phase_ends is None:
            return None
        return max(0.0, round(self.phase_ends - asyncio.get_running_loop().time(), 1))

    def state_for(self, slot):
        in_round = self.status in ("chat", "vote")
        return {
            "type": "state",
            "status": self.status,
            "round": self.round,
            "rounds": self.config.rounds,
            "you": slot.label,
            "players": list(LABELS),
            "waiting": {"joined": self.joined_count(), "total": len(self.slots)},
            # Seconds rather than a clock time, so a wrong clock on the player's computer does not matter.
            "seconds_left": self.seconds_left() if in_round else None,
            # Round feedback (DECISIONS.md): the previous round's anonymous vote counts.
            "last_tally": self.vote_counts(self.round - 1) if in_round and self.round > 1 else None,
            "your_vote": self.votes.get(self.round, {}).get(slot.label) if self.status == "vote" else None,
        }

    async def send(self, slot, payload):
        if slot.socket is not None:
            try:
                await slot.socket.send_json(payload)
            except Exception:
                pass  # the disconnect handler cleans up

    async def broadcast_state(self):
        for slot in self.slots:
            await self.send(slot, self.state_for(slot))

    async def send_error(self, slot, message):
        await self.send(slot, {"type": "error", "message": message})

    async def save_slot(self, slot):
        async with SessionLocal() as db:
            await db.execute(
                update(Participant)
                .where(Participant.id == slot.id)
                .values(
                    label=slot.label, token=slot.token, joined_at=slot.joined_at, connected=slot.socket is not None
                )
            )
            await db.commit()

    # --- joining ---------------------------------------------------------

    def take_label(self, slot):
        """Give a joining player (human or AI) a random label from those still free.

        Drawing at join time, for everyone the same way, means a player's own label
        says nothing about which other labels are human or AI.
        """
        taken = {s.label for s in self.slots if s.label is not None}
        slot.label = random.choice([label for label in LABELS if label not in taken])

    def claim_human_slot(self, slot):
        self.take_label(slot)
        slot.token = str(uuid.uuid4())
        slot.joined_at = datetime.now(timezone.utc)

    async def ai_join(self, slot):
        await asyncio.sleep(random.uniform(*AI_JOIN_DELAY))
        if self.status != "waiting":
            return
        self.take_label(slot)
        slot.joined_at = datetime.now(timezone.utc)
        await self.save_slot(slot)
        await self.after_join()

    async def after_join(self):
        if self.status == "waiting" and self.joined_count() == len(self.slots):
            await self.start()
        else:
            await self.broadcast_state()

    async def start(self):
        self.status = "chat"  # set right away, so a second join can never start the session twice
        self.round = 1
        self.spawn(self.run_rounds())

    # --- rounds ----------------------------------------------------------

    async def save_session(self, **values):
        async with SessionLocal() as db:
            await db.execute(update(SessionRow).where(SessionRow.id == self.id).values(**values))
            await db.commit()

    async def enter_phase(self, status, seconds):
        self.status = status
        self.phase_ends = asyncio.get_running_loop().time() + seconds
        await self.save_session(status=status, current_round=self.round)
        await self.broadcast_state()

    async def run_rounds(self):
        for rnd in range(1, self.config.rounds + 1):
            self.round = rnd
            await self.enter_phase("chat", self.config.chat_seconds)
            for agent in self.agents:
                self.spawn(agent.chat_round(rnd, self.config.chat_seconds))
            await asyncio.sleep(self.config.chat_seconds)

            self.votes[rnd] = {}
            self.all_voted = asyncio.Event()
            await self.enter_phase("vote", self.config.vote_seconds)
            for agent in self.agents:
                self.spawn(agent.vote(rnd, self.config.vote_seconds))
            try:
                await asyncio.wait_for(self.all_voted.wait(), self.config.vote_seconds)
            except asyncio.TimeoutError:
                pass  # players who did not vote abstained
        await self.finish()

    def everyone_voted(self):
        return all(s.label in self.votes[self.round] for s in self.slots)

    async def finish(self):
        result = pick_decision_maker(self.votes, self.config.rounds, LABELS, self.rng)
        self.status = "results"
        self.phase_ends = None
        self.results = {
            "type": "results",
            "decision_maker": result.decision_maker,
            "final_tally": result.tally,
            "tie_broken": result.tie_broken,
            "round_tallies": [
                {"round": rnd, "tally": self.vote_counts(rnd)} for rnd in range(1, self.config.rounds + 1)
            ],
        }
        await self.save_session(
            status=self.status,
            decision_maker=result.decision_maker,
            tie_broken=result.tie_broken,
            finished_at=datetime.now(timezone.utc),
        )
        await self.broadcast_state()
        for slot in self.slots:
            await self.send(slot, self.results)

    async def release_if_gone(self, slot, token):
        """In the waiting room, free a human's slot if they have no socket after the grace period.

        `token` pins the check to the player it was started for, so it never frees a slot
        that has since been taken by someone else.
        """
        await asyncio.sleep(RECONNECT_GRACE)
        if self.status == "waiting" and slot.token == token and slot.socket is None:
            slot.label = None  # back in the pool for the next player who joins
            slot.token = None
            slot.joined_at = None
            await self.save_slot(slot)
            await self.broadcast_state()

    # --- chat ------------------------------------------------------------

    async def handle_client_message(self, slot, msg):
        kind = msg.get("type") if isinstance(msg, dict) else None
        if kind == "chat":
            await self.receive_chat(slot, msg.get("text"))
        elif kind == "vote":
            await self.receive_vote(slot, msg.get("target"))
        else:
            await self.send_error(slot, "Unknown message.")

    async def receive_chat(self, slot, text):
        """Validate a chat message from a human's socket."""
        if self.status != "chat":
            return await self.send_error(slot, "Chat is only open while a discussion round is running.")
        if not isinstance(text, str):
            return await self.send_error(slot, "Message must be text.")
        text = text.strip()
        if not text:
            return await self.send_error(slot, "Message is empty.")
        if len(text) > MAX_MESSAGE_LENGTH:
            return await self.send_error(slot, f"Message is longer than {MAX_MESSAGE_LENGTH} characters.")
        await self.post_chat(slot, text)

    async def post_chat(self, slot, text):
        """Save a chat message and send it to all players.

        Humans and AI players both go through here, so their messages look exactly alike.
        """
        now = datetime.now(timezone.utc)
        async with SessionLocal() as db:
            db.add(Message(session_id=self.id, round=self.round, participant_id=slot.id, text=text, created_at=now))
            await db.commit()
        event = {"type": "chat", "round": self.round, "from": slot.label, "text": text, "ts": now.isoformat()}
        self.chat_log.append(event)
        for other in self.slots:
            await self.send(other, event)
        for agent in self.agents:
            agent.on_chat(event)

    # --- votes -----------------------------------------------------------

    async def receive_vote(self, slot, target):
        if self.status != "vote":
            return await self.send_error(slot, "Voting is only open after a discussion round.")
        if target not in LABELS:
            return await self.send_error(slot, "Vote for Player A, B or C.")
        rnd = self.round  # the next round may start while we wait for the database below
        round_votes = self.votes[rnd]
        if slot.label in round_votes:
            return await self.send_error(slot, "You already voted this round.")
        round_votes[slot.label] = target  # recorded before any await, so a quick second vote is refused
        target_slot = next(s for s in self.slots if s.label == target)
        async with SessionLocal() as db:
            db.add(Vote(session_id=self.id, round=rnd, voter_id=slot.id, target_id=target_slot.id))
            await db.commit()
        await self.send(slot, {"type": "vote_ack", "round": rnd, "target": target})
        if self.status == "vote" and self.round == rnd and self.everyone_voted():
            self.all_voted.set()

    # --- sockets ---------------------------------------------------------

    async def connect(self, slot, websocket):
        old = slot.socket
        slot.socket = websocket  # set first, so the old socket's disconnect() leaves this one alone
        if old is not None:
            # Same seat opened again (reload or duplicated tab): only the newest socket may act for it.
            try:
                await old.close()
            except Exception:
                pass  # already closed
        await self.save_slot(slot)
        await websocket.send_json(self.state_for(slot))
        for event in self.chat_log:  # a reloaded page gets the discussion so far
            await websocket.send_json(event)
        if self.results:
            await websocket.send_json(self.results)

    async def disconnect(self, slot, websocket):
        if slot.socket is not websocket:
            return  # an older socket of a player who has already reconnected
        slot.socket = None
        await self.save_slot(slot)
        if self.status == "waiting":
            self.spawn(self.release_if_gone(slot, slot.token))


runners: dict[int, SessionRunner] = {}
_join_lock = asyncio.Lock()


async def _create_session(config):
    async with SessionLocal() as db:
        row = SessionRow(config=asdict(config))
        db.add(row)
        await db.flush()
        # No labels yet: each player draws one when they join.
        participants = [Participant(session_id=row.id, kind=kind) for kind in config.participants]
        db.add_all(participants)
        await db.commit()
        runner = SessionRunner(row.id, [Slot(p.id, p.kind) for p in participants], config)
    runners[runner.id] = runner
    for slot in runner.slots:
        if slot.kind == "ai":
            runner.spawn(runner.ai_join(slot))
    return runner


async def join_human(config):
    """Seat a human in the open waiting session, or create a new one. Returns (runner, slot)."""
    async with _join_lock:
        runner = next((r for r in runners.values() if r.status == "waiting" and r.open_human_slot()), None)
        if runner is None:
            runner = await _create_session(config)
        slot = runner.open_human_slot()
        runner.claim_human_slot(slot)
        await runner.save_slot(slot)
        runner.spawn(runner.release_if_gone(slot, slot.token))  # frees the slot if no socket ever connects
        await runner.after_join()
    return runner, slot
