"""Live sessions: joining, the waiting room and state broadcasts.

Live state (slots, sockets, timers) lives in memory in this one backend process.
Every change is also written to Postgres as the record of what happened.

Blind condition: state sent to clients never includes a slot's kind (human/ai)
or how many humans a session needs.
"""
import asyncio
import random
import uuid
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import update

from app.db import Participant, SessionLocal
from app.db import Session as SessionRow

LABELS = ("A", "B", "C")
AI_JOIN_DELAY = (5, 30)  # seconds after session creation, random per AI
RECONNECT_GRACE = 10  # seconds a waiting human may be without a socket before the slot is freed


class Slot:
    def __init__(self, id, kind):
        self.id = id
        self.label = None  # drawn at random when the player joins, see take_label()
        self.kind = kind  # server-side only, never sent to clients
        self.token = None
        self.joined_at = None
        self.socket = None


class SessionRunner:
    def __init__(self, id, slots):
        self.id = id
        self.slots = slots
        self.status = "waiting"
        self.round = 0
        self._tasks = set()

    # --- helpers ---------------------------------------------------------

    def spawn(self, coro):
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def joined_count(self):
        return sum(s.joined_at is not None for s in self.slots)

    def open_human_slot(self):
        return next((s for s in self.slots if s.kind == "human" and s.joined_at is None), None)

    def slot_for_token(self, token):
        return next((s for s in self.slots if s.token is not None and s.token == token), None)

    def state_for(self, slot):
        return {
            "type": "state",
            "status": self.status,
            "round": self.round,
            "you": slot.label,
            "players": list(LABELS),
            "waiting": {"joined": self.joined_count(), "total": len(self.slots)},
        }

    async def broadcast_state(self):
        for slot in self.slots:
            if slot.socket is not None:
                try:
                    await slot.socket.send_json(self.state_for(slot))
                except Exception:
                    pass  # the disconnect handler cleans up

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
        self.status = "chat"
        self.round = 1
        async with SessionLocal() as db:
            await db.execute(
                update(SessionRow).where(SessionRow.id == self.id).values(status=self.status, current_round=self.round)
            )
            await db.commit()
        await self.broadcast_state()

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

    # --- sockets ---------------------------------------------------------

    async def connect(self, slot, websocket):
        slot.socket = websocket
        await self.save_slot(slot)
        await websocket.send_json(self.state_for(slot))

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
        runner = SessionRunner(row.id, [Slot(p.id, p.kind) for p in participants])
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
