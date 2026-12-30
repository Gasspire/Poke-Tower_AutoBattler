from typing import Any

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from poketower.api.schemas import (
    Attack,
    BattleEnd,
    BattleEvent,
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
