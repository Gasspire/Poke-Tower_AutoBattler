from typing import Any

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from poketower.api.schemas import (
    Attack,
    BattleEnd,
    BattleEvent,
    BattleOutcome,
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


@pytest.mark.parametrize(
    ("effectiveness", "damage"), [(0, 0), (0.25, 5), (0.5, 10), (1, 20), (2, 40), (4, 80)]
)
def test_attack_accepts_every_effectiveness_of_the_game(effectiveness: float, damage: int) -> None:
    # Act
    event = Attack.model_validate(attack_payload(effectiveness=effectiveness, damage=damage))

    # Assert
    assert event.effectiveness == effectiveness


def test_attack_without_effect_rejects_damage() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="an attack with effectiveness 0 deals no damage"):
        Attack.model_validate(attack_payload(effectiveness=0, damage=5))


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
        (Attack, attack_payload(move=""), "move"),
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
    """Build a won battle with every type of event, with the given fields changed."""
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
            attack_payload(tick=14, side="ENEMY", target_side="PLAYER", damage=60, target_hp=40),
            attack_payload(tick=20, damage=65, target_hp=0),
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
        Attack,
        Attack,
        BattleEnd,
    ]


def test_battle_result_accepts_only_the_final_event() -> None:
    # Arrange
    payload = battle_result_payload(
        winner="DRAW", player_hp=100, enemy_hp=100, events=[battle_end_payload(winner="DRAW")]
    )

    # Act
    result = BattleResult.model_validate(payload)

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


def finished_battle_payload(
    winner: str, player_hp: int, enemy_hp: int, enemy_max_hp: int = 100
) -> dict[str, Any]:
    """Build a battle where one hit per side, on the last tick, leaves the given HP."""
    player_damage = max(0, 100 - player_hp)
    enemy_damage = max(0, enemy_max_hp - enemy_hp)
    return battle_result_payload(
        winner=winner,
        player_hp=player_hp,
        enemy_hp=enemy_hp,
        enemy_max_hp=enemy_max_hp,
        events=[
            attack_payload(tick=20, damage=enemy_damage, target_hp=enemy_hp),
            attack_payload(
                tick=20,
                side="ENEMY",
                target_side="PLAYER",
                damage=player_damage,
                target_hp=player_hp,
            ),
            battle_end_payload(winner=winner),
        ],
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


@pytest.mark.parametrize(
    ("winner", "player_hp", "enemy_hp", "expected"),
    [
        ("ENEMY", 60, 40, "PLAYER"),
        ("DRAW", 60, 40, "PLAYER"),
        ("PLAYER", 40, 60, "ENEMY"),
        ("DRAW", 40, 60, "ENEMY"),
        ("PLAYER", 50, 50, "DRAW"),
        ("ENEMY", 50, 50, "DRAW"),
    ],
)
def test_battle_result_rejects_a_winner_that_does_not_match_the_hp_percentages(
    winner: str, player_hp: int, enemy_hp: int, expected: str
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=f"the winner must be {expected}"):
        BattleResult.model_validate(finished_battle_payload(winner, player_hp, enemy_hp))


@pytest.mark.parametrize(
    ("player_hp", "enemy_hp", "expected"),
    [(60, 90, "PLAYER"), (40, 150, "ENEMY"), (50, 100, "DRAW")],
)
def test_battle_result_compares_percentages_and_not_hp(
    player_hp: int, enemy_hp: int, expected: str
) -> None:
    # Arrange
    payload = finished_battle_payload(expected, player_hp, enemy_hp, enemy_max_hp=200)

    # Act
    result = BattleResult.model_validate(payload)

    # Assert
    assert result.winner == expected


def test_battle_result_accepts_a_hit_stronger_than_the_remaining_hp() -> None:
    # Arrange
    payload = finished_battle_payload("PLAYER", 40, 0)
    payload["events"][0]["damage"] = 130

    # Act
    result = BattleResult.model_validate(payload)

    # Assert
    assert result.enemy_hp == 0


def test_battle_result_accepts_a_confused_hit_on_its_own_bar() -> None:
    # Arrange
    payload = finished_battle_payload("PLAYER", 40, 0)
    payload["events"][1] |= {"side": "PLAYER", "target_slot": None}

    # Act
    result = BattleResult.model_validate(payload)

    # Assert
    assert result.player_hp == 40


@pytest.mark.parametrize(
    "events",
    [
        [attack_payload(damage=30, target_hp=95)],
        [attack_payload(damage=30, target_hp=999)],
        [attack_payload(), dot_tick_payload(damage=5, target_hp=70)],
    ],
    ids=["attack", "above-maximum", "dot"],
)
def test_battle_result_rejects_a_hit_that_leaves_the_wrong_hp(
    events: list[dict[str, Any]],
) -> None:
    # Arrange
    payload = battle_result_payload(events=[*events, battle_end_payload()])

    # Act / Assert
    with pytest.raises(ValidationError, match="target_hp must be"):
        BattleResult.model_validate(payload)


@pytest.mark.parametrize(
    "changes",
    [{"player_hp": 41}, {"enemy_hp": 1}],
)
def test_battle_result_rejects_remaining_hp_that_differ_from_the_events(
    changes: dict[str, int],
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="remaining HP must match the events"):
        BattleResult.model_validate(battle_result_payload(**changes))


def test_battle_result_accepts_damage_over_time_on_the_player_bar() -> None:
    # Arrange
    dot = dot_tick_payload(side="PLAYER", damage=5, target_hp=95)
    payload = battle_result_payload(
        winner="ENEMY", player_hp=95, enemy_hp=100, events=[dot, battle_end_payload(winner="ENEMY")]
    )

    # Act
    result = BattleResult.model_validate(payload)

    # Assert
    assert result.player_hp == 95


@pytest.mark.parametrize(("winner", "player_hp", "enemy_hp"), [("PLAYER", 40, 0), ("ENEMY", 0, 40)])
def test_battle_result_rejects_a_battle_that_continues_after_an_empty_bar(
    winner: str, player_hp: int, enemy_hp: int
) -> None:
    # Arrange
    payload = finished_battle_payload(winner, player_hp, enemy_hp)
    payload["ticks"] = 21
    payload["events"][-1]["tick"] = 21

    # Act / Assert
    with pytest.raises(ValidationError, match="the battle must end when a bar reaches 0"):
        BattleResult.model_validate(payload)


BATTLES = {
    "PLAYER": finished_battle_payload("PLAYER", 40, 0),
    "ENEMY": finished_battle_payload("ENEMY", 0, 40),
    "DRAW": finished_battle_payload("DRAW", 50, 50),
}


def battle_outcome_payload(winner: str, **changes: Any) -> dict[str, Any]:
    """Build a valid outcome for the given winner, with the given fields changed."""
    is_victory = winner == "PLAYER"
    return {
        "battle": BATTLES[winner],
        "coins_earned": 2,
        "streak_bonus": 0,
        "coins": 5,
        "lives_lost": 0 if is_victory else 1,
        "lives": 3 if is_victory else 2,
        "next_screen": "LINEUP",
    } | changes


@pytest.mark.parametrize("winner", ["PLAYER", "ENEMY", "DRAW"])
def test_battle_outcome_accepts_each_winner(winner: str) -> None:
    # Arrange
    payload = battle_outcome_payload(winner)

    # Act
    outcome = BattleOutcome.model_validate(payload)

    # Assert
    assert outcome.model_dump(mode="json") == payload


@pytest.mark.parametrize("winner", ["ENEMY", "DRAW"])
def test_battle_outcome_accepts_the_loss_of_the_last_life(winner: str) -> None:
    # Arrange
    payload = battle_outcome_payload(winner, lives=0, next_screen="GAME_OVER")

    # Act
    outcome = BattleOutcome.model_validate(payload)

    # Assert
    assert outcome.lives == 0


@pytest.mark.parametrize("next_screen", ["BOSS_BENCH_OVERFLOW", "BOSS_REWARD", "VICTORY"])
def test_battle_outcome_accepts_the_boss_screens_after_a_victory(next_screen: str) -> None:
    # Act
    outcome = BattleOutcome.model_validate(
        battle_outcome_payload("PLAYER", next_screen=next_screen)
    )

    # Assert
    assert outcome.next_screen == next_screen


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("coins_earned", -1),
        ("streak_bonus", -1),
        ("coins", -1),
        ("lives_lost", -1),
        ("lives_lost", 2),
        ("lives", -1),
        ("lives", 4),
    ],
)
def test_battle_outcome_rejects_a_value_out_of_range(field: str, value: int) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BattleOutcome.model_validate(battle_outcome_payload("PLAYER", **{field: value}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


@pytest.mark.parametrize(("winner", "lives_lost"), [("PLAYER", 1), ("ENEMY", 0), ("DRAW", 0)])
def test_battle_outcome_rejects_lives_lost_that_do_not_match_the_winner(
    winner: str, lives_lost: int
) -> None:
    # Arrange
    payload = battle_outcome_payload(winner, lives_lost=lives_lost)

    # Act / Assert
    with pytest.raises(ValidationError, match="lives_lost must be"):
        BattleOutcome.model_validate(payload)


@pytest.mark.parametrize(
    ("lives", "next_screen"), [(0, "LINEUP"), (1, "GAME_OVER"), (2, "GAME_OVER")]
)
def test_battle_outcome_rejects_lives_that_do_not_match_the_next_screen(
    lives: int, next_screen: str
) -> None:
    # Arrange
    payload = battle_outcome_payload("ENEMY", lives=lives, next_screen=next_screen)

    # Act / Assert
    with pytest.raises(ValidationError, match="lives must be 0 on GAME_OVER and only there"):
        BattleOutcome.model_validate(payload)


@pytest.mark.parametrize("winner", ["ENEMY", "DRAW"])
@pytest.mark.parametrize("next_screen", ["BOSS_BENCH_OVERFLOW", "BOSS_REWARD", "VICTORY"])
def test_battle_outcome_rejects_the_boss_screens_after_a_defeat(
    winner: str, next_screen: str
) -> None:
    # Arrange
    payload = battle_outcome_payload(winner, next_screen=next_screen)

    # Act / Assert
    with pytest.raises(ValidationError, match=f"{next_screen} is only possible after a victory"):
        BattleOutcome.model_validate(payload)


@pytest.mark.parametrize(
    ("winner", "lives", "next_screen"),
    [("PLAYER", 0, "GAME_OVER"), ("ENEMY", 3, "LINEUP"), ("DRAW", 3, "LINEUP")],
)
def test_battle_outcome_rejects_impossible_lives_before_the_battle(
    winner: str, lives: int, next_screen: str
) -> None:
    # Arrange
    payload = battle_outcome_payload(winner, lives=lives, next_screen=next_screen)

    # Act / Assert
    with pytest.raises(ValidationError, match="lives before the battle must be 1 to 3"):
        BattleOutcome.model_validate(payload)


@pytest.mark.parametrize("lives", [1, 3])
def test_battle_outcome_accepts_the_limits_of_lives_after_a_victory(lives: int) -> None:
    # Act
    outcome = BattleOutcome.model_validate(battle_outcome_payload("PLAYER", lives=lives))

    # Assert
    assert outcome.lives == lives


@pytest.mark.parametrize(
    ("coins_earned", "streak_bonus", "coins"),
    [(3, 1, 8), (2, 2, 5), (4, 1, 4), (0, 0, 0)],
    ids=["usual", "all-bonus", "no-coins-before", "no-coins"],
)
def test_battle_outcome_accepts_consistent_coins_after_a_victory(
    coins_earned: int, streak_bonus: int, coins: int
) -> None:
    # Arrange
    payload = battle_outcome_payload(
        "PLAYER", coins_earned=coins_earned, streak_bonus=streak_bonus, coins=coins
    )

    # Act
    outcome = BattleOutcome.model_validate(payload)

    # Assert
    assert outcome.model_dump(mode="json") == payload


@pytest.mark.parametrize(
    ("winner", "changes", "message"),
    [
        (
            "PLAYER",
            {"coins_earned": 2, "streak_bonus": 3},
            "streak_bonus must not exceed coins_earned",
        ),
        ("ENEMY", {"streak_bonus": 1}, "streak_bonus is only given after a victory"),
        ("DRAW", {"streak_bonus": 1}, "streak_bonus is only given after a victory"),
        ("PLAYER", {"coins_earned": 6, "coins": 5}, "coins_earned must not exceed coins"),
    ],
    ids=["bonus-above-earned", "bonus-after-defeat", "bonus-after-draw", "earned-above-total"],
)
def test_battle_outcome_rejects_inconsistent_coins(
    winner: str, changes: dict[str, int], message: str
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        BattleOutcome.model_validate(battle_outcome_payload(winner, **changes))
