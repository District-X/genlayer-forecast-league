# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

# ForecastLeague — a multi-round, no-stakes forecasting league for GenLayer.
#
# Problem: forecasting skill is only measurable over many questions, yet
# onchain prediction tools are built around money: markets need liquidity,
# pots need a counterparty. A community that wants a season-long accuracy
# leaderboard — who actually calls events well, round after round — has
# no lightweight primitive: picks are scattered in chat, resolution is
# argued by hand, and nobody's track record survives the season.
#
# This contract is that primitive, deliberately without funds:
#   1. Anyone creates a round: a yes/no question, explicit resolution
#      criteria, an entry deadline and a resolution time.
#   2. Players enter one locked pick ("yes" or "no") per round before
#      the entry deadline. Entries after the deadline are rejected, one
#      entry per player per round, picks cannot be changed — the record
#      is the point.
#   3. After the resolution time anyone submits an evidence URL; the
#      contract fetches the page and validators settle the round by LLM
#      consensus through the equivalence principle. The verdict payload
#      is enumerable and consistency-checked: a Boolean "resolved" flag
#      plus a code ("yes" / "no" / "unresolved"), where resolved must be
#      true exactly when the code is "yes" or "no". Malformed or
#      inconsistent verdicts revert before any score moves.
#   4. Scoring is deterministic: a correct pick earns 10 points, a wrong
#      pick earns 0, an unresolved round scores nobody. Per-player
#      totals (points, correct, wrong, rounds played) accumulate across
#      rounds, so accuracy history is permanent and queryable.
#
# How this differs from the sibling primitives: PredictionPot is a single
# two-sided pot settled once; the escrows grade paid work. ForecastLeague
# holds no GEN at all — it is a repeated, many-player reputation ledger
# whose only asset is a trustworthy score.
#
# Network target: GenLayer Studio (61999) / Studio Next (61997).
# Author: Malaka (District-X) — Builder contribution, Dec 2026.

import json
from datetime import datetime

from dataclasses import dataclass
from genlayer import *

POINTS_PER_CORRECT = 10
MAX_ENTRANTS_PER_ROUND = 200


@allow_storage
@dataclass
class Round:
    id: str
    creator: Address
    question: str
    criteria: str
    entry_deadline: u256
    resolution_time: u256
    status: str  # open | resolved | unresolved
    outcome: str  # "" | "yes" | "no" | "unresolved"
    entrants: str  # comma-joined hex addresses, in entry order
    entrant_count: u256


@allow_storage
@dataclass
class Entry:
    round_id: str
    player: str  # hex address
    side: str  # "yes" | "no"
    scored: bool


@allow_storage
@dataclass
class Player:
    points: u256
    correct: u256
    wrong: u256
    rounds_played: u256


class ForecastLeague(gl.Contract):
    rounds: TreeMap[str, Round]
    entries: TreeMap[str, Entry]  # key: "<round_id>|<player hex>"
    players: TreeMap[str, Player]  # key: player hex
    round_count: u256

    def __init__(self):
        self.round_count = 0

    # -- internal helpers -------------------------------------------------

    def _now(self) -> int:
        raw = gl.message_raw["datetime"]
        if isinstance(raw, (int, float)):
            return int(raw)
        return int(datetime.fromisoformat(str(raw)).timestamp())

    def _get_round(self, round_id: str) -> Round:
        if round_id not in self.rounds:
            raise gl.vm.UserError("Round not found")
        return self.rounds[round_id]

    def _judge(self, question: str, criteria: str, evidence_url: str) -> str:
        def judge() -> str:
            web_data = gl.nondet.web.render(evidence_url, mode="text")
            task = f"""
Settle a yes/no forecasting question from the evidence page.

Question: {question}

Resolution criteria:
{criteria}

Evidence page content:
{web_data}

Respond in JSON:
{{
    "resolved": bool, // true only if the evidence clearly decides the question
    "code": str // exactly one of: "yes" (evidence clearly shows the answer is yes under the criteria), "no" (evidence clearly shows the answer is no), "unresolved" (evidence missing, ambiguous, or not yet decisive). "resolved" must be true exactly when "code" is "yes" or "no", and false exactly when "code" is "unresolved".
}}

It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
        """
            result = gl.nondet.exec_prompt(task, response_format="json")
            return json.dumps(result, sort_keys=True)

        verdict = json.loads(gl.eq_principle.strict_eq(judge))
        resolved = verdict.get("resolved")
        code = verdict.get("code")
        if not isinstance(resolved, bool) or code not in ("yes", "no", "unresolved"):
            raise gl.vm.UserError("Malformed verdict")
        if resolved is not (code in ("yes", "no")):
            raise gl.vm.UserError("Inconsistent verdict")
        return str(code)

    # -- round lifecycle ----------------------------------------------------

    @gl.public.write
    def create_round(
        self,
        question: str,
        criteria: str,
        entry_deadline: u256,
        resolution_time: u256,
    ) -> str:
        if question == "" or criteria == "":
            raise gl.vm.UserError("Question and criteria are required")
        now = self._now()
        if entry_deadline <= now:
            raise gl.vm.UserError("Entry deadline must be in the future")
        if resolution_time <= entry_deadline:
            raise gl.vm.UserError("Resolution time must be after the entry deadline")

        round_id = f"round_{self.round_count}"
        self.round_count += 1
        self.rounds[round_id] = Round(
            id=round_id,
            creator=gl.message.sender_address,
            question=question,
            criteria=criteria,
            entry_deadline=entry_deadline,
            resolution_time=resolution_time,
            status="open",
            outcome="",
            entrants="",
            entrant_count=0,
        )
        return round_id

    @gl.public.write
    def enter_round(self, round_id: str, side: str) -> None:
        # One locked pick per player per round, only before the deadline.
        rnd = self._get_round(round_id)
        if rnd.status != "open":
            raise gl.vm.UserError("Round is no longer open")
        if side not in ("yes", "no"):
            raise gl.vm.UserError("Side must be yes or no")
        if self._now() > int(rnd.entry_deadline):
            raise gl.vm.UserError("Entry deadline has passed")
        player = gl.message.sender_address.as_hex
        key = f"{round_id}|{player}"
        if key in self.entries:
            raise gl.vm.UserError("Player already entered this round")
        if int(rnd.entrant_count) >= MAX_ENTRANTS_PER_ROUND:
            raise gl.vm.UserError("Round is full")

        self.entries[key] = Entry(round_id=round_id, player=player, side=side, scored=False)
        rnd.entrants = player if rnd.entrants == "" else f"{rnd.entrants},{player}"
        rnd.entrant_count += 1

    @gl.public.write
    def resolve_round(self, round_id: str, evidence_url: str) -> None:
        # Anyone may trigger resolution after the resolution time. Scores
        # move exactly once, deterministically, from the consensus code.
        rnd = self._get_round(round_id)
        if rnd.status != "open":
            raise gl.vm.UserError("Round is already settled")
        if self._now() < int(rnd.resolution_time):
            raise gl.vm.UserError("Resolution time has not arrived yet")
        if evidence_url == "":
            raise gl.vm.UserError("Evidence URL is required")

        outcome = self._judge(rnd.question, rnd.criteria, evidence_url)
        rnd.outcome = outcome
        rnd.status = "unresolved" if outcome == "unresolved" else "resolved"

        if rnd.entrants == "":
            return
        for player in rnd.entrants.split(","):
            entry = self.entries[f"{round_id}|{player}"]
            entry.scored = True
            stats = self.players.get(player)
            if stats is None:
                stats = Player(points=0, correct=0, wrong=0, rounds_played=0)
            stats.rounds_played += 1
            if outcome != "unresolved":
                if entry.side == outcome:
                    stats.correct += 1
                    stats.points += POINTS_PER_CORRECT
                else:
                    stats.wrong += 1
            self.players[player] = stats

    # -- views --------------------------------------------------------------

    @gl.public.view
    def get_round(self, round_id: str) -> dict:
        rnd = self._get_round(round_id)
        return {
            "id": rnd.id,
            "creator": rnd.creator.as_hex,
            "question": rnd.question,
            "criteria": rnd.criteria,
            "entry_deadline": int(rnd.entry_deadline),
            "resolution_time": int(rnd.resolution_time),
            "status": rnd.status,
            "outcome": rnd.outcome,
            "entrant_count": int(rnd.entrant_count),
        }

    @gl.public.view
    def get_entrants(self, round_id: str) -> list:
        rnd = self._get_round(round_id)
        return [] if rnd.entrants == "" else rnd.entrants.split(",")

    @gl.public.view
    def get_entry(self, round_id: str, player: str) -> dict:
        key = f"{round_id}|{Address(player).as_hex}"
        if key not in self.entries:
            raise gl.vm.UserError("Entry not found")
        entry = self.entries[key]
        return {
            "round_id": entry.round_id,
            "player": entry.player,
            "side": entry.side,
            "scored": entry.scored,
        }

    @gl.public.view
    def get_player(self, player: str) -> dict:
        stats = self.players.get(Address(player).as_hex)
        if stats is None:
            return {"points": 0, "correct": 0, "wrong": 0, "rounds_played": 0}
        return {
            "points": int(stats.points),
            "correct": int(stats.correct),
            "wrong": int(stats.wrong),
            "rounds_played": int(stats.rounds_played),
        }

    @gl.public.view
    def get_round_count(self) -> int:
        return int(self.round_count)
