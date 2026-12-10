"""Rule-based AI player: no LLM, works offline (DECISIONS.md, "AI behavior").

It chats from template pools at random times, taking as long to "type" each message as a
person would, and votes after a short random delay.
Everything goes through the same SessionRunner paths as a human (post_chat,
receive_vote), so its messages and votes look exactly like a human's.
This is the one place to swap in an LLM later.
"""
import asyncio
import random
import re

from app.tally import leaders

MESSAGES_PER_ROUND = (2, 3)
CHAT_WINDOW = (0.05, 0.6)  # it starts typing between 5% and 60% of the chat time (3–36 s of 60 s)
TYPING_SPEED = (3, 5)  # characters per second, a casual typist
THINK_TIME = (0.5, 2)  # seconds before starting to type
VOTE_DELAY = (2, 8)  # seconds of "thinking" before voting
FOLLOW_LEADER_CHANCE = 0.7  # in later rounds, chance of voting for the previous round's leader
REACT_CHANCE = 0.7  # chance of answering when someone mentions this player
READ_DELAY = (1, 3)  # seconds to read a mention before starting to type the answer

OPENERS = ["hey all", "hi everyone", "hey", "hi :)", "hello hello"]

ROUND_1 = [
    "so how do we want to decide this?",
    "i think it should be someone who stays calm and fair",
    "honestly i don't mind who it is, just someone who'll actually think it through",
    "what would you each do as decision maker?",
    "i'd be ok doing it but happy for someone else to as well",
    "maybe whoever has the clearest reasoning?",
    "anyone want to volunteer?",
    "i'd rather it be someone who listens to everyone first",
    "not sure yet tbh, let's hear from everyone",
    "someone organised would be good i think",
    "do we vote for ourselves or is that weird lol",
    "i guess it depends what the decisions are about",
    "whoever's most patient probably",
]

# Round 2+ messages. {leader} is the previous round's leader (only used when there is one).
LATER_ROUND = [
    "does anyone want to change their vote?",
    "i think we're mostly on the same page",
    "makes sense to me so far",
    "ok let's not overthink it",
    "anything we haven't talked about yet?",
    "i'm pretty settled on my vote",
    "same as last round for me probably",
    "i could go either way honestly",
    "ok i think i know who i'm voting for",
    "anyone still undecided?",
]
LATER_ROUND_LEADER = [
    "ok so {leader} got the most votes last round",
    "{leader} seems like a decent pick to me",
    "i'm fine sticking with {leader}",
    "{leader}, would you be ok doing it?",
    "no objections to {leader} from me",
]
LATER_ROUND_SELF_LEADER = [
    "looks like i got the most votes, happy to do it if that's ok with everyone",
    "i'm ok doing it, but say if you'd rather someone else",
]

# Answers when someone mentions this player; they fit both a question and a statement.
REACTIONS = [
    "hmm good question {sender}",
    "{sender} i'm not sure yet tbh",
    "yeah {sender} i think so",
    "honestly {sender} whoever wants it most?",
    "{sender} i'd be fine with that",
    "not sure, what do you think {sender}?",
]


def mentions(text, label):
    """True if `text` mentions this player: "player B", or a standalone capital B.

    A capital "A" followed by a lowercase word ("A good leader...") is the article, not Player A.
    """
    if re.search(rf"\bplayer\s*{label}\b", text, re.IGNORECASE):
        return True
    standalone = rf"(?<!\w){label}(?!\w)"
    if label == "A":
        standalone += r"(?! [a-z])"
    return re.search(standalone, text) is not None


class AIPlayer:
    def __init__(self, runner, slot, rng=None):
        self.runner = runner
        self.slot = slot
        self.rng = rng or random.Random()
        self.reacted_in_round = set()
        self.speaking = asyncio.Lock()  # one message at a time, so planned messages and replies never overlap
        self.last_post = None  # event-loop time of this player's last message

    @property
    def label(self):
        return self.slot.label

    def still_in(self, status, rnd):
        return self.runner.status == status and self.runner.round == rnd

    def unused(self, pool):
        """Templates nobody has said yet this session, so two AI players never repeat each other."""
        said = {event["text"] for event in self.runner.chat_log}
        return [text for text in pool if text not in said]

    def has_spoken(self, rnd):
        """Whether this player already said something this round (a greeting only makes sense first)."""
        return any(e["from"] == self.label and e["round"] == rnd for e in self.runner.chat_log)

    def typing_time(self, text):
        """Seconds to think and type `text`: longer messages take longer, like a person typing."""
        return self.rng.uniform(*THINK_TIME) + len(text) / self.rng.uniform(*TYPING_SPEED)

    async def say(self, rnd, pick):
        """Choose a message, "type" it, then post it.

        Typing starts now, or once this player's previous message is out, and takes time in
        proportion to the message's length. Nothing is posted if `pick()` returns None (its
        pool is used up) or if someone else said the same line while this player was typing.
        """
        async with self.speaking:
            text = pick()
            if not text:
                return
            loop = asyncio.get_running_loop()
            start = max(loop.time(), self.last_post or 0.0)
            await asyncio.sleep(max(0.0, start + self.typing_time(text) - loop.time()))
            if not self.still_in("chat", rnd):
                return
            if not self.unused([text]):
                # Someone said it while we were typing. Drop it: posting another line at once
                # would be a reply no person could type that fast.
                return
            self.last_post = loop.time()
            await self.runner.post_chat(self.slot, text)

    # --- chat ------------------------------------------------------------

    def pick_message(self, rnd, first):
        if rnd == 1:
            pool = self.unused(OPENERS if first else ROUND_1)
            return self.rng.choice(pool) if pool else None
        leader = self.previous_leader(rnd)
        if leader == self.label:
            pool = LATER_ROUND + LATER_ROUND_SELF_LEADER
        elif leader:
            pool = LATER_ROUND + [t.format(leader=leader) for t in LATER_ROUND_LEADER]
        else:
            pool = LATER_ROUND
        pool = self.unused(pool)
        return self.rng.choice(pool) if pool else None

    async def chat_round(self, rnd, seconds):
        lo, hi = (seconds * f for f in CHAT_WINDOW)
        times = sorted(self.rng.uniform(lo, hi) for _ in range(self.rng.randint(*MESSAGES_PER_ROUND)))
        start = asyncio.get_running_loop().time()
        for at in times:
            await asyncio.sleep(max(0.0, start + at - asyncio.get_running_loop().time()))
            if not self.still_in("chat", rnd):
                return
            await self.say(rnd, lambda: self.pick_message(rnd, first=not self.has_spoken(rnd)))

    def on_chat(self, event):
        """Called for every chat message from someone else; sometimes answers a mention."""
        rnd = event["round"]
        if event["from"] == self.label or rnd in self.reacted_in_round:
            return
        if not mentions(event["text"], self.label) or self.rng.random() > REACT_CHANCE:
            return
        self.reacted_in_round.add(rnd)
        self.runner.spawn(self.react(rnd, event["from"]))

    async def react(self, rnd, sender):
        await asyncio.sleep(self.rng.uniform(*READ_DELAY))

        def pick():
            pool = self.unused([t.format(sender=sender) for t in REACTIONS])
            return self.rng.choice(pool) if pool else None

        await self.say(rnd, pick)

    # --- voting ----------------------------------------------------------

    def previous_leaders(self, rnd):
        """The labels with the most votes in the round before `rnd` (more than one if tied)."""
        return leaders(self.runner.vote_counts(rnd - 1))

    def previous_leader(self, rnd):
        """The single leader of the round before `rnd`, or None if it was a tie."""
        top = self.previous_leaders(rnd)
        return top[0] if len(top) == 1 else None

    def choose_vote(self, rnd):
        if rnd == 1:
            others = [s.label for s in self.runner.slots if s.label != self.label]
            return self.rng.choice(others)
        leader = self.rng.choice(self.previous_leaders(rnd))  # random if tied
        if self.rng.random() < FOLLOW_LEADER_CHANCE:
            return leader
        # Otherwise someone else: not the leader, and not itself (as in round 1) unless no one is left.
        others = [s.label for s in self.runner.slots if s.label not in (leader, self.label)]
        return self.rng.choice(others or [leader])

    async def vote(self, rnd, seconds):
        lo, hi = VOTE_DELAY
        await asyncio.sleep(self.rng.uniform(lo, min(hi, seconds * 0.8)))
        if self.still_in("vote", rnd):
            await self.runner.receive_vote(self.slot, self.choose_vote(rnd))
