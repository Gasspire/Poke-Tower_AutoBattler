from typing import Any

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from poketower.api.schemas import (
    Attack,
    BattleEnd,
    BattleEvent,
    BattleResult,
    DotTick,
    SkippedTurn,
    StatusApplied,
)
from poketower.domain.battle import StatusEffect

EVENT_ADAPTER: TypeAdapter[BattleEvent] = TypeAdapter(BattleEvent)


def attack_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid attack payload, with the given fields changed."""
    return {
        "type": "Attack",
        "tick": 8,
        "side": "PLAYER",
        "slot": 0,
        "target_side": "ENEMY",
        "target_slot": 0,
        "move": "Vine Whip",
        "effectiveness": 2,
        "damage": 30,
        "target_hp": 70,
    } | changes


def status_applied_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid status payload, with the given fields changed."""
    return {
        "type": "StatusApplied",
        "tick": 8,
        "side": "ENEMY",
        "slot": 0,
        "effect": "BURN",
        "duration_ticks": 20,
    } | changes


def dot_tick_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid damage-over-time payload, with the given fields changed."""
    return {
        "type": "DotTick",
        "tick": 10,
        "side": "ENEMY",
        "slot": 0,
        "effect": "BURN",
        "damage": 5,
        "target_hp": 65,
    } | changes


def skipped_turn_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid skipped turn payload, with the given fields changed."""
    return {
        "type": "SkippedTurn",
        "tick": 12,
        "side": "ENEMY",
        "slot": 0,
        "effect": "SLEEP",
    } | changes


def battle_end_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid battle end payload, with the given fields changed."""
    return {"type": "BattleEnd", "tick": 20, "winner": "PLAYER"} | changes


@pytest.mark.parametrize(
    ("payload", "event_class"),
    [
        (attack_payload(), Attack),
        (status_applied_payload(), StatusApplied),
        (dot_tick_payload(), DotTick),
        (skipped_turn_payload(), SkippedTurn),
        (battle_end_payload(), BattleEnd),
    ],
)
def test_event_type_selects_the_class(
    payload: dict[str, Any], event_class: type[BaseModel]
) -> None:
    # Act
    event = EVENT_ADAPTER.validate_python(payload)

    # Assert
    assert type(event) is event_class
    assert event.model_dump(mode="json") == payload


def test_unknown_event_type_is_rejected() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        EVENT_ADAPTER.validate_python(battle_end_payload(type="Heal"))

    # Assert
    [detail] = error.value.errors()
    assert detail["type"] == "union_tag_invalid"


@pytest.mark.parametrize("effectiveness", [0, 0.25, 0.5, 1, 2, 4])
def test_attack_accepts_every_effectiveness_of_the_game(effectiveness: float) -> None:
    # Act
    event = Attack.model_validate(attack_payload(effectiveness=effectiveness))

    # Assert
    assert event.effectiveness == effectiveness


def test_effectiveness_values_appear_in_the_json_schema() -> None:
    # Act
    schema = Attack.model_json_schema()

    # Assert
    assert schema["properties"]["effectiveness"]["enum"] == [0, 0.25, 0.5, 1, 2, 4]


def test_confused_attack_hits_its_own_side_without_a_target_slot() -> None:
    # Arrange
    payload = attack_payload(target_side="PLAYER", target_slot=None)

    # Act
    event = Attack.model_validate(payload)

    # Assert
    assert event.target_side is event.side
    assert event.target_slot is None


def test_status_applied_accepts_an_unknown_duration() -> None:
    # Act
    event = StatusApplied.model_validate(status_applied_payload(duration_ticks=None))

    # Assert
    assert event.duration_ticks is None


@pytest.mark.parametrize("effect", list(StatusEffect))
def test_status_applied_accepts_every_effect(effect: StatusEffect) -> None:
    # Act
    event = StatusApplied.model_validate(status_applied_payload(effect=effect.value))

    # Assert
    assert event.effect is effect


@pytest.mark.parametrize("effect", ["BURN", "POISON"])
def test_dot_tick_accepts_effects_that_deal_damage(effect: str) -> None:
    # Act
    event = DotTick.model_validate(dot_tick_payload(effect=effect))

    # Assert
    assert event.effect == effect


@pytest.mark.parametrize("effect", ["PARALYSIS", "FREEZE", "SLEEP"])
def test_skipped_turn_accepts_effects_that_stop_attacks(effect: str) -> None:
    # Act
    event = SkippedTurn.model_validate(skipped_turn_payload(effect=effect))

    # Assert
    assert event.effect == effect


@pytest.mark.parametrize(
    ("event_class", "payload", "field"),
    [
        (Attack, attack_payload(effectiveness=3), "effectiveness"),
        (Attack, attack_payload(slot=6), "slot"),
        (Attack, attack_payload(slot=-1), "slot"),
        (Attack, attack_payload(target_slot=6), "target_slot"),
        (Attack, attack_payload(damage=-1), "damage"),
        (Attack, attack_payload(target_hp=-1), "target_hp"),
        (Attack, attack_payload(tick=-1), "tick"),
        (StatusApplied, status_applied_payload(slot=6), "slot"),
        (StatusApplied, status_applied_payload(duration_ticks=-1), "duration_ticks"),
        (DotTick, dot_tick_payload(effect="FREEZE"), "effect"),
        (DotTick, dot_tick_payload(damage=-1), "damage"),
        (DotTick, dot_tick_payload(target_hp=-1), "target_hp"),
        (SkippedTurn, skipped_turn_payload(effect="BURN"), "effect"),
        (SkippedTurn, skipped_turn_payload(effect="CONFUSION"), "effect"),
        (BattleEnd, battle_end_payload(tick=-1), "tick"),
    ],
)
def test_event_rejects_an_invalid_value(
    event_class: type[BaseModel], payload: dict[str, Any], field: str
) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        event_class.model_validate(payload)

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


def battle_result_payload(**changes: Any) -> dict[str, Any]:
    """Build a won battle with one event of each type, with the given fields changed."""
    return {
        "winner": "PLAYER",
        "ticks": 20,
        "player_hp": 40,
        "player_max_hp": 100,
        "enemy_hp": 0,
        "enemy_max_hp": 100,
        "events": [
            attack_payload(tick=8),
            status_applied_payload(tick=8),
            dot_tick_payload(tick=10),
            skipped_turn_payload(tick=12),
            battle_end_payload(tick=20),
        ],
    } | changes


def test_battle_result_survives_a_json_round_trip() -> None:
    # Arrange
    payload = battle_result_payload()
    result = BattleResult.model_validate(payload)

    # Act
    read_back = BattleResult.model_validate_json(result.model_dump_json())

    # Assert
    assert read_back == result
    assert read_back.model_dump(mode="json") == payload
    assert [type(event) for event in read_back.events] == [
        Attack,
        StatusApplied,
        DotTick,
        SkippedTurn,
        BattleEnd,
    ]


def test_battle_result_accepts_only_the_final_event() -> None:
    # Act
    result = BattleResult.model_validate(battle_result_payload(events=[battle_end_payload()]))

    # Assert
    assert len(result.events) == 1


def test_battle_result_rejects_an_empty_event_list() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BattleResult.model_validate(battle_result_payload(events=[]))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("events",)
    assert detail["type"] == "too_short"


@pytest.mark.parametrize(
    ("events", "message"),
    [
        ([attack_payload()], "the last event must be BattleEnd"),
        ([battle_end_payload(), attack_payload(tick=20)], "the last event must be BattleEnd"),
        ([battle_end_payload(), battle_end_payload()], "BattleEnd must appear only once"),
        (
            [attack_payload(tick=10), attack_payload(tick=9), battle_end_payload()],
            "event ticks must not decrease",
        ),
        (
            [attack_payload(tick=21), battle_end_payload(tick=20)],
            "event ticks must not decrease",
        ),
        ([battle_end_payload(winner="ENEMY")], "BattleEnd must match the winner"),
        ([battle_end_payload(tick=19)], "BattleEnd must match the ticks"),
    ],
    ids=[
        "no-end",
        "end-not-last",
        "two-ends",
        "ticks-decrease",
        "end-before-last-tick",
        "other-winner",
        "other-tick",
    ],
)
def test_battle_result_rejects_an_inconsistent_event_list(
    events: list[dict[str, Any]], message: str
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        BattleResult.model_validate(battle_result_payload(events=events))


def test_battle_result_schema_declares_the_event_discriminator() -> None:
    # Act
    schema = BattleResult.model_json_schema(mode="serialization")

    # Assert
    discriminator = schema["properties"]["events"]["items"]["discriminator"]
    assert discriminator["propertyName"] == "type"
    assert set(discriminator["mapping"]) == {
        "Attack",
        "StatusApplied",
        "DotTick",
        "SkippedTurn",
        "BattleEnd",
    }
    assert all("type" in schema["$defs"][name]["required"] for name in discriminator["mapping"])


def finished_battle_payload(winner: str, player_hp: int, enemy_hp: int) -> dict[str, Any]:
    """Build a battle with the given winner and remaining HP, out of 100 for both sides."""
    return battle_result_payload(
        winner=winner,
        player_hp=player_hp,
        enemy_hp=enemy_hp,
        events=[battle_end_payload(winner=winner)],
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [("player_hp", -1), ("enemy_hp", -1), ("player_max_hp", 0), ("enemy_max_hp", 0)],
)
def test_battle_result_rejects_hp_out_of_range(field: str, value: int) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BattleResult.model_validate(battle_result_payload(**{field: value}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


@pytest.mark.parametrize(("player_hp", "enemy_hp"), [(101, 50), (50, 101)])
def test_battle_result_rejects_hp_above_the_maximum(player_hp: int, enemy_hp: int) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="remaining HP must not exceed the maximum"):
        BattleResult.model_validate(finished_battle_payload("PLAYER", player_hp, enemy_hp))


@pytest.mark.parametrize(
    ("winner", "player_hp", "enemy_hp"),
    [
        ("PLAYER", 100, 0),
        ("PLAYER", 0, 0),
        ("ENEMY", 0, 100),
        ("PLAYER", 60, 40),
        ("ENEMY", 40, 60),
        ("DRAW", 50, 50),
    ],
)
def test_battle_result_accepts_a_winner_that_matches_the_bars(
    winner: str, player_hp: int, enemy_hp: int
) -> None:
    # Act
    result = BattleResult.model_validate(finished_battle_payload(winner, player_hp, enemy_hp))

    # Assert
    assert result.winner == winner


@pytest.mark.parametrize(
    ("winner", "player_hp", "enemy_hp", "expected"),
    [
        ("ENEMY", 40, 0, "PLAYER"),
        ("DRAW", 40, 0, "PLAYER"),
        ("ENEMY", 0, 0, "PLAYER"),
        ("DRAW", 0, 0, "PLAYER"),
        ("PLAYER", 0, 40, "ENEMY"),
        ("DRAW", 0, 40, "ENEMY"),
    ],
)
def test_battle_result_rejects_a_winner_that_does_not_match_an_empty_bar(
    winner: str, player_hp: int, enemy_hp: int, expected: str
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=f"the winner must be {expected}"):
        BattleResult.model_validate(finished_battle_payload(winner, player_hp, enemy_hp))
