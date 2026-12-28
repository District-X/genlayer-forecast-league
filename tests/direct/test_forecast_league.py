"""Direct-mode tests for ForecastLeague.

Run: PYTHONPATH=. pytest tests/direct/ -v (requires genlayer-test).
Covers round creation guards, one locked entry per player, entry
deadline enforcement, LLM resolution (mocked) for yes/no/unresolved,
deterministic scoring across rounds, and malformed/inconsistent
verdict rejection. Multi-validator consensus is Studio integration
scope, as with the sibling primitives.
"""

import json
import sys

import pytest

from tests.direct.conftest import to_hex

ENTRY_DEADLINE = 4102444800   # 2100-01-01
RESOLUTION = 4102531200       # 2100-01-02
AFTER_ENTRY_ISO = "2100-01-01T12:00:00Z"
AFTER_RESOLUTION_ISO = "2100-01-03T00:00:00Z"


def _warp(direct_vm, iso):
    direct_vm.warp(iso)
    gl = sys.modules.get("genlayer.gl")
    if gl is not None and hasattr(gl, "message_raw"):
        gl.message_raw["datetime"] = iso


def _create(direct_vm, contract, creator):
    direct_vm.sender = creator
    return contract.create_round(
        "Will the release ship before March?",
        "Yes if the official changelog shows a stable release dated before 1 March.",
        ENTRY_DEADLINE, RESOLUTION,
    )


def _enter(direct_vm, contract, player, side, round_id="round_0"):
    direct_vm.sender = player
    contract.enter_round(round_id, side)


def _mock_verdict(direct_vm, payload):
    direct_vm.mock_web(r".*example\.com/changelog.*",
                       {"status": 200, "body": "Stable release shipped 12 February."})
    direct_vm.mock_llm(r".*Settle a yes/no forecasting.*", json.dumps(payload))


def test_create_round(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    rid = _create(direct_vm, c, direct_alice)
    assert rid == "round_0"
    rnd = c.get_round(rid)
    assert rnd["creator"] == to_hex(direct_alice)
    assert rnd["status"] == "open" and rnd["entrant_count"] == 0
    assert c.get_round_count() == 1


def test_create_bad_times_and_empty_rejected(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    direct_vm.sender = direct_alice
    with pytest.raises(Exception):
        c.create_round("", "Criteria", ENTRY_DEADLINE, RESOLUTION)
    with pytest.raises(Exception):
        c.create_round("Q?", "Criteria", RESOLUTION, ENTRY_DEADLINE)


def test_enter_and_duplicate_rejected(direct_vm, direct_deploy, direct_alice, direct_bob):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _enter(direct_vm, c, direct_bob, "no")
    assert c.get_round("round_0")["entrant_count"] == 2
    assert c.get_entrants("round_0") == [to_hex(direct_alice), to_hex(direct_bob)]
    assert c.get_entry("round_0", to_hex(direct_alice))["side"] == "yes"
    with pytest.raises(Exception):  # one locked pick per player
        _enter(direct_vm, c, direct_alice, "no")
    with pytest.raises(Exception):  # bad side
        _enter(direct_vm, c, direct_bob, "maybe", round_id="round_0")


def test_enter_after_deadline_rejected(direct_vm, direct_deploy, direct_alice, direct_bob):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _warp(direct_vm, AFTER_ENTRY_ISO)
    with pytest.raises(Exception):
        _enter(direct_vm, c, direct_bob, "yes")


def test_resolve_yes_scores_correct_players(direct_vm, direct_deploy, direct_alice, direct_bob):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _enter(direct_vm, c, direct_bob, "no")
    _mock_verdict(direct_vm, {"resolved": True, "code": "yes"})
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    c.resolve_round("round_0", "https://example.com/changelog")
    rnd = c.get_round("round_0")
    assert rnd["status"] == "resolved" and rnd["outcome"] == "yes"
    alice = c.get_player(to_hex(direct_alice))
    bob = c.get_player(to_hex(direct_bob))
    assert alice == {"points": 10, "correct": 1, "wrong": 0, "rounds_played": 1}
    assert bob == {"points": 0, "correct": 0, "wrong": 1, "rounds_played": 1}
    assert c.get_entry("round_0", to_hex(direct_alice))["scored"] is True


def test_resolve_unresolved_scores_nobody(direct_vm, direct_deploy, direct_alice, direct_bob):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _enter(direct_vm, c, direct_bob, "no")
    _mock_verdict(direct_vm, {"resolved": False, "code": "unresolved"})
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    c.resolve_round("round_0", "https://example.com/changelog")
    assert c.get_round("round_0")["status"] == "unresolved"
    for player in (direct_alice, direct_bob):
        stats = c.get_player(to_hex(player))
        assert stats["points"] == 0 and stats["correct"] == 0 and stats["wrong"] == 0
        assert stats["rounds_played"] == 1


def test_resolve_too_early_and_double_rejected(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _mock_verdict(direct_vm, {"resolved": True, "code": "yes"})
    with pytest.raises(Exception):  # resolution time not reached
        c.resolve_round("round_0", "https://example.com/changelog")
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    c.resolve_round("round_0", "https://example.com/changelog")
    with pytest.raises(Exception):  # already settled
        c.resolve_round("round_0", "https://example.com/changelog")
    with pytest.raises(Exception):  # settled round takes no entries
        _enter(direct_vm, c, direct_alice, "no")


def test_inconsistent_verdict_reverts(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _mock_verdict(direct_vm, {"resolved": True, "code": "unresolved"})
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    with pytest.raises(Exception):
        c.resolve_round("round_0", "https://example.com/changelog")
    assert c.get_round("round_0")["status"] == "open"  # nothing scored


def test_malformed_verdict_reverts(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes")
    _mock_verdict(direct_vm, {"resolved": "yes", "code": "maybe"})
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    with pytest.raises(Exception):
        c.resolve_round("round_0", "https://example.com/changelog")
    assert c.get_round("round_0")["status"] == "open"


def test_scores_accumulate_across_rounds(direct_vm, direct_deploy, direct_alice, direct_bob):
    c = direct_deploy("contracts/forecast_league.py")
    _create(direct_vm, c, direct_alice)
    _create(direct_vm, c, direct_alice)
    _enter(direct_vm, c, direct_alice, "yes", round_id="round_0")
    _enter(direct_vm, c, direct_alice, "yes", round_id="round_1")
    _enter(direct_vm, c, direct_bob, "no", round_id="round_1")
    _mock_verdict(direct_vm, {"resolved": True, "code": "yes"})
    _warp(direct_vm, AFTER_RESOLUTION_ISO)
    c.resolve_round("round_0", "https://example.com/changelog")
    c.resolve_round("round_1", "https://example.com/changelog")
    alice = c.get_player(to_hex(direct_alice))
    assert alice == {"points": 20, "correct": 2, "wrong": 0, "rounds_played": 2}
    bob = c.get_player(to_hex(direct_bob))
    assert bob == {"points": 0, "correct": 0, "wrong": 1, "rounds_played": 1}


def test_unknown_round_and_player_defaults(direct_vm, direct_deploy, direct_alice):
    c = direct_deploy("contracts/forecast_league.py")
    with pytest.raises(Exception):
        c.get_round("round_99")
    assert c.get_player(to_hex(direct_alice)) == {
        "points": 0, "correct": 0, "wrong": 0, "rounds_played": 0}
