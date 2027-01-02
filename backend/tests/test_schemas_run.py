from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from poketower.api.schemas import (
    BenchStack,
    BossReward,
    EnemySlot,
    LineupUnit,
    Modifier,
    NextEnemy,
    RewardKind,
    RunScreen,
    RunState,
    RunStats,
    ShopOffer,
)
from poketower.domain.battle import EnemyType
from poketower.domain.modifier import STATUS_TYPES, ModifierId
from poketower.domain.pokemon_type import PokemonType

UNTYPED_MODIFIERS = [
    ModifierId.EXTRA_COIN,
    ModifierId.CHEAP_REROLL,
    ModifierId.EXTRA_BENCH_SLOT,
    ModifierId.FREE_REROLL,
    ModifierId.EXTRA_SHOP_OFFER,
]

FIRE_STATUS = Modifier(id=ModifierId.TYPE_STATUS_EFFECT, pokemon_type=PokemonType.FIRE)
FIRE_DAMAGE = Modifier(id=ModifierId.TYPE_DAMAGE_BOOST, pokemon_type=PokemonType.FIRE)
DAMAGE_CARD = Modifier(id=ModifierId.TYPE_DAMAGE_BOOST, pokemon_type=None)
EXTRA_COIN = Modifier(id=ModifierId.EXTRA_COIN, pokemon_type=None)


@pytest.mark.parametrize("pokemon_type", list(PokemonType))
def test_type_damage_boost_accepts_every_type(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_DAMAGE_BOOST, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(STATUS_TYPES))
def test_type_status_effect_accepts_types_with_a_status_effect(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_STATUS_EFFECT, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(set(PokemonType) - STATUS_TYPES))
def test_type_status_effect_rejects_types_without_a_status_effect(
    pokemon_type: PokemonType,
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="has no status effect"):
        Modifier(id=ModifierId.TYPE_STATUS_EFFECT, pokemon_type=pokemon_type)


def test_type_status_effect_rejects_a_missing_type() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="needs a Pokémon type"):
        Modifier(id=ModifierId.TYPE_STATUS_EFFECT, pokemon_type=None)


def test_type_damage_boost_accepts_a_type_not_chosen_yet() -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_DAMAGE_BOOST, pokemon_type=None)

    # Assert
    assert modifier.pokemon_type is None


@pytest.mark.parametrize("modifier_id", UNTYPED_MODIFIERS)
def test_other_modifiers_accept_only_a_null_type(modifier_id: ModifierId) -> None:
    # Act
    modifier = Modifier(id=modifier_id, pokemon_type=None)

    # Assert
    assert modifier.pokemon_type is None
    with pytest.raises(ValidationError, match="does not take a Pokémon type"):
        Modifier(id=modifier_id, pokemon_type=PokemonType.FIRE)


def test_modifier_type_must_be_given_even_when_null() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        Modifier.model_validate({"id": "EXTRA_COIN"})

    # Assert
    [detail] = error.value.errors()
    assert detail["type"] == "missing"
    assert detail["loc"] == ("pokemon_type",)


def test_reward_kind_has_exact_values() -> None:
    # Act
    values = [kind.value for kind in RewardKind]

    # Assert
    assert values == ["LIFE", "STATUS", "MODIFIER"]


@pytest.mark.parametrize(
    ("kind", "modifier"),
    [
        (RewardKind.LIFE, None),
        (RewardKind.STATUS, FIRE_STATUS),
        (RewardKind.MODIFIER, DAMAGE_CARD),
        *[
            (RewardKind.MODIFIER, Modifier(id=modifier_id, pokemon_type=None))
            for modifier_id in UNTYPED_MODIFIERS
        ],
    ],
)
def test_boss_reward_accepts_a_modifier_of_its_kind(
    kind: RewardKind, modifier: Modifier | None
) -> None:
    # Act
    reward = BossReward(index=0, kind=kind, available=True, modifier=modifier)

    # Assert
    assert reward.modifier == modifier


@pytest.mark.parametrize(
    ("kind", "modifier", "message"),
    [
        (RewardKind.LIFE, FIRE_STATUS, "LIFE reward has no modifier"),
        (RewardKind.LIFE, EXTRA_COIN, "LIFE reward has no modifier"),
        (RewardKind.STATUS, None, "STATUS reward needs a TYPE_STATUS_EFFECT modifier"),
        (RewardKind.STATUS, FIRE_DAMAGE, "STATUS reward needs a TYPE_STATUS_EFFECT modifier"),
        (RewardKind.STATUS, EXTRA_COIN, "STATUS reward needs a TYPE_STATUS_EFFECT modifier"),
        (RewardKind.MODIFIER, None, "MODIFIER reward needs a generic modifier"),
        (RewardKind.MODIFIER, FIRE_STATUS, "MODIFIER reward needs a generic modifier"),
        (
            RewardKind.MODIFIER,
            FIRE_DAMAGE,
            "the player chooses the type of a TYPE_DAMAGE_BOOST card",
        ),
    ],
)
def test_boss_reward_rejects_a_modifier_of_another_kind(
    kind: RewardKind, modifier: Modifier | None, message: str
) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        BossReward(index=0, kind=kind, available=True, modifier=modifier)


@pytest.mark.parametrize("index", [0, 2])
def test_boss_reward_accepts_the_limits_of_index(index: int) -> None:
    # Act
    reward = BossReward(index=index, kind=RewardKind.LIFE, available=True, modifier=None)

    # Assert
    assert reward.index == index


@pytest.mark.parametrize("index", [-1, 3])
def test_boss_reward_rejects_an_index_out_of_range(index: int) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BossReward(index=index, kind=RewardKind.LIFE, available=True, modifier=None)

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("index",)


def enemy_slots(*species_ids: str | None) -> list[EnemySlot | None]:
    """Build enemy slots from species ids, with None for the empty ones."""
    return [
        None if species_id is None else EnemySlot(species_id=species_id, is_shiny=False)
        for species_id in species_ids
    ]


def test_trainer_team_accepts_empty_slots_and_mixed_species() -> None:
    # Arrange
    slots = enemy_slots("rattata", None, "pidgey", None, None, "zubat")

    # Act
    enemy = NextEnemy(type=EnemyType.TRAINER, slots=slots)

    # Assert
    assert enemy.slots == slots


def test_boss_team_accepts_the_same_species_in_all_slots() -> None:
    # Arrange
    slots = enemy_slots(*["onix"] * 6)

    # Act
    enemy = NextEnemy(type=EnemyType.BOSS, slots=slots)

    # Assert
    assert enemy.slots == slots


@pytest.mark.parametrize("enemy_type", list(EnemyType))
@pytest.mark.parametrize(("size", "error_type"), [(5, "too_short"), (7, "too_long")])
def test_enemy_team_rejects_a_size_other_than_six(
    enemy_type: EnemyType, size: int, error_type: str
) -> None:
    # Arrange
    slots = enemy_slots(*["onix"] * size)

    # Act
    with pytest.raises(ValidationError) as error:
        NextEnemy(type=enemy_type, slots=slots)

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("slots",)
    assert detail["type"] == error_type


@pytest.mark.parametrize(
    ("last_species", "message"),
    [
        (None, "a boss occupies all 6 slots"),
        ("golduck", "a boss has the same species in every slot"),
    ],
)
def test_boss_team_rejects_one_wrong_slot(last_species: str | None, message: str) -> None:
    # Arrange
    slots = enemy_slots(*["onix"] * 5, last_species)

    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        NextEnemy(type=EnemyType.BOSS, slots=slots)


@pytest.mark.parametrize("enemy_type", list(EnemyType))
def test_enemy_team_rejects_six_empty_slots(enemy_type: EnemyType) -> None:
    # Arrange
    slots = enemy_slots(*[None] * 6)

    # Act / Assert
    with pytest.raises(ValidationError, match="an enemy team needs at least one Pokémon"):
        NextEnemy(type=enemy_type, slots=slots)


def test_trainer_team_accepts_a_single_pokemon() -> None:
    # Arrange
    slots = enemy_slots(None, None, "rattata", None, None, None)

    # Act
    enemy = NextEnemy(type=EnemyType.TRAINER, slots=slots)

    # Assert
    assert enemy.slots == slots


def bench_stack_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid bench stack payload, with the given fields changed."""
    return {
        "stack_id": "s_01",
        "species_id": "pidgey",
        "is_shiny": False,
        "uids": ["u_01", "u_02"],
        "pending_evolution": False,
    } | changes


def shop_offer_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid store offer payload, with the given fields changed."""
    return {"index": 0, "species_id": "pidgey", "cost": 1, "sold": False} | changes


def run_stats_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid run stats payload, with the given fields changed."""
    return {"battles_won": 0, "battles_lost": 0, "rerolls_used": 0, "merges_done": 0} | changes


def test_lineup_unit_keeps_its_fields() -> None:
    # Arrange
    payload = {
        "uid": "u_01",
        "species_id": "bulbasaur",
        "is_shiny": False,
        "pending_evolution": True,
    }

    # Act
    unit = LineupUnit.model_validate(payload)

    # Assert
    assert unit.model_dump() == payload


@pytest.mark.parametrize("uids", [["u_01"], ["u_01", "u_02"]])
def test_bench_stack_accepts_distinct_uids(uids: list[str]) -> None:
    # Arrange
    payload = bench_stack_payload(uids=uids)

    # Act
    stack = BenchStack.model_validate(payload)

    # Assert
    assert stack.model_dump() == payload


def test_bench_stack_rejects_an_empty_uid_list() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BenchStack.model_validate(bench_stack_payload(uids=[]))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("uids",)
    assert detail["type"] == "too_short"


def test_bench_stack_rejects_a_repeated_uid() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="uids must be distinct"):
        BenchStack.model_validate(bench_stack_payload(uids=["u_01", "u_01"]))


@pytest.mark.parametrize("changes", [{"index": 0}, {"index": 3}, {"cost": 1}])
def test_shop_offer_accepts_the_limits(changes: dict[str, int]) -> None:
    # Arrange
    payload = shop_offer_payload(**changes)

    # Act
    offer = ShopOffer.model_validate(payload)

    # Assert
    assert offer.model_dump() == payload


@pytest.mark.parametrize(("field", "value"), [("index", -1), ("index", 4), ("cost", 0)])
def test_shop_offer_rejects_a_value_out_of_range(field: str, value: int) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        ShopOffer.model_validate(shop_offer_payload(**{field: value}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


def test_run_stats_accept_zero() -> None:
    # Arrange
    payload = run_stats_payload()

    # Act
    stats = RunStats.model_validate(payload)

    # Assert
    assert stats.model_dump() == payload


@pytest.mark.parametrize("field", ["battles_won", "battles_lost", "rerolls_used", "merges_done"])
def test_run_stats_reject_a_negative_count(field: str) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        RunStats.model_validate(run_stats_payload(**{field: -1}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


def lineup_unit_payload(uid: str, species_id: str) -> dict[str, Any]:
    """Build a valid lineup unit payload."""
    return {
        "uid": uid,
        "species_id": species_id,
        "is_shiny": False,
        "pending_evolution": False,
    }


def trainer_payload(*species_ids: str) -> dict[str, Any]:
    """Build a valid trainer payload, with the slots after the given species left empty."""
    slots: list[dict[str, Any] | None] = [
        {"species_id": species_id, "is_shiny": False} for species_id in species_ids
    ]
    return {"type": "TRAINER", "slots": slots + [None] * (6 - len(slots))}


def floor_1_payload(**changes: Any) -> dict[str, Any]:
    """Build the payload of a run that has just started, with the given fields changed."""
    return {
        "id": "run_01",
        "trainer_name": "Red",
        "screen": "LINEUP",
        "stage": 1,
        "seed": 42,
        "floor": 1,
        "lives": 3,
        "coins": 2,
        "win_streak": 0,
        "max_tier": 2,
        "active_lineup_slots": 3,
        "bench_capacity": 4,
        "lineup": [lineup_unit_payload("u_01", "bulbasaur"), None, None],
        "bench": [],
        "modifiers": [],
        "shop_offers": [
            shop_offer_payload(index=0, species_id="pidgey"),
            shop_offer_payload(index=1, species_id="rattata"),
            shop_offer_payload(index=2, species_id="gastly"),
        ],
        "reroll_cost": 2,
        "shop_locked": False,
        "next_enemy": trainer_payload("rattata", "pidgey"),
        "defeated_bosses": [],
        "pending_boss_rewards": [],
        "stats": run_stats_payload(),
    } | changes


def floor_12_payload(**changes: Any) -> dict[str, Any]:
    """Build the payload of a run in its second phase, with the given fields changed."""
    return (
        floor_1_payload(
            stage=2,
            floor=12,
            lives=2,
            coins=5,
            win_streak=3,
            max_tier=3,
            active_lineup_slots=4,
            lineup=[
                lineup_unit_payload("u_01", "ivysaur"),
                lineup_unit_payload("u_02", "onix"),
                None,
                lineup_unit_payload("u_03", "vulpix"),
            ],
            bench=[bench_stack_payload(uids=["u_04", "u_05"])],
            modifiers=[{"id": "TYPE_STATUS_EFFECT", "pokemon_type": "Fire"}],
            next_enemy=trainer_payload("zubat", "geodude", "machop"),
            defeated_bosses=["onix"],
            stats=run_stats_payload(battles_won=11, battles_lost=1, rerolls_used=4, merges_done=2),
        )
        | changes
    )


def test_run_screen_has_exact_values() -> None:
    # Act
    values = [screen.value for screen in RunScreen]

    # Assert
    assert values == ["LINEUP", "BOSS_BENCH_OVERFLOW", "BOSS_REWARD", "VICTORY", "GAME_OVER"]


@pytest.mark.parametrize(
    "payload", [floor_1_payload(), floor_12_payload()], ids=["floor-1", "floor-12"]
)
def test_run_state_survives_a_json_round_trip(payload: dict[str, Any]) -> None:
    # Arrange
    run = RunState.model_validate(payload)

    # Act
    read_back = RunState.model_validate_json(run.model_dump_json())

    # Assert
    assert read_back == run
    assert run.model_dump(mode="json") == payload


def test_run_state_json_has_exactly_the_contract_fields() -> None:
    # Arrange
    expected = {
        "id",
        "trainer_name",
        "screen",
        "stage",
        "seed",
        "floor",
        "lives",
        "coins",
        "win_streak",
        "max_tier",
        "active_lineup_slots",
        "bench_capacity",
        "lineup",
        "bench",
        "modifiers",
        "shop_offers",
        "reroll_cost",
        "shop_locked",
        "next_enemy",
        "defeated_bosses",
        "pending_boss_rewards",
        "stats",
    }

    # Act
    fields = RunState.model_validate(floor_1_payload()).model_dump(mode="json").keys()

    # Assert
    assert fields == expected


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("stage", 5),
        ("seed", 0),
        ("seed", 2**53 - 1),
        ("floor", 49),
        ("lives", 1),
        ("coins", 0),
        ("win_streak", 49),
        ("max_tier", 5),
        ("reroll_cost", 0),
    ],
)
def test_run_state_accepts_the_limits(field: str, value: int) -> None:
    # Act
    run = RunState.model_validate(floor_1_payload(**{field: value}))

    # Assert
    assert getattr(run, field) == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", ""),
        ("trainer_name", ""),
        ("stage", 0),
        ("stage", 6),
        ("seed", -1),
        ("seed", 2**53),
        ("floor", 0),
        ("floor", 51),
        ("lives", -1),
        ("lives", 4),
        ("coins", -1),
        ("win_streak", -1),
        ("max_tier", 1),
        ("max_tier", 6),
        ("active_lineup_slots", 2),
        ("active_lineup_slots", 7),
        ("bench_capacity", 3),
        ("reroll_cost", -1),
    ],
)
def test_run_state_rejects_a_value_out_of_range(field: str, value: int | str) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        RunState.model_validate(floor_1_payload(**{field: value}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


@pytest.mark.parametrize("size", [2, 4])
def test_run_state_rejects_a_lineup_that_does_not_match_the_active_slots(size: int) -> None:
    # Arrange
    payload = floor_1_payload(active_lineup_slots=3, lineup=[None] * size)

    # Act / Assert
    with pytest.raises(ValidationError, match="lineup must have one entry per active slot"):
        RunState.model_validate(payload)


def bench_of(size: int) -> list[dict[str, Any]]:
    """Build a bench with the given number of single-copy stacks, each of a different species."""
    species = ["pidgey", "rattata", "gastly", "machop", "zubat", "seel", "vulpix"]
    return [
        bench_stack_payload(stack_id=f"s_{n}", species_id=species[n], uids=[f"b_{n}"])
        for n in range(size)
    ]


@pytest.mark.parametrize("capacity", [4, 5])
def test_run_state_accepts_a_full_bench(capacity: int) -> None:
    # Arrange
    payload = floor_1_payload(bench_capacity=capacity, bench=bench_of(capacity))

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert len(run.bench) == capacity


def test_run_state_rejects_more_stacks_than_the_bench_capacity() -> None:
    # Arrange
    payload = floor_1_payload(bench_capacity=4, bench=bench_of(5))

    # Act / Assert
    with pytest.raises(ValidationError, match="bench has more stacks than its capacity"):
        RunState.model_validate(payload)


@pytest.mark.parametrize(
    "changes",
    [
        {
            "lineup": [
                lineup_unit_payload("u_01", "bulbasaur"),
                lineup_unit_payload("u_01", "pidgey"),
                None,
            ]
        },
        {"bench": [bench_stack_payload(uids=["u_01"])]},
        {
            "bench": [
                bench_stack_payload(stack_id="s_01", uids=["u_02"]),
                bench_stack_payload(stack_id="s_02", species_id="rattata", uids=["u_02"]),
            ]
        },
    ],
    ids=["within-lineup", "lineup-and-bench", "two-stacks"],
)
def test_run_state_rejects_a_repeated_uid(changes: dict[str, Any]) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="uids must be distinct across lineup and bench"):
        RunState.model_validate(floor_1_payload(**changes))


EXTRA_SHOP_OFFER_PAYLOAD = {"id": "EXTRA_SHOP_OFFER", "pokemon_type": None}


def offers_with_indexes(*indexes: int) -> list[dict[str, Any]]:
    """Build one store offer per given index, each with a different species."""
    species = ["pidgey", "rattata", "gastly", "machop", "zubat"]
    return [
        shop_offer_payload(index=index, species_id=species_id)
        for index, species_id in zip(indexes, species, strict=False)
    ]


def test_run_state_rejects_two_offers_with_the_same_index() -> None:
    # Arrange
    payload = floor_1_payload(shop_offers=offers_with_indexes(0, 1, 1))

    # Act / Assert
    with pytest.raises(ValidationError, match="store offers must have distinct indexes"):
        RunState.model_validate(payload)


@pytest.mark.parametrize("sold", [False, True])
def test_run_state_rejects_two_offers_of_the_same_species(sold: bool) -> None:
    # Arrange
    offers = [
        shop_offer_payload(index=0, species_id="rattata", sold=sold),
        shop_offer_payload(index=1, species_id="rattata"),
    ]

    # Act / Assert
    with pytest.raises(ValidationError, match="store offers must have distinct species"):
        RunState.model_validate(floor_1_payload(shop_offers=offers))


def test_run_state_accepts_four_offers_with_the_extra_offer_modifier() -> None:
    # Arrange
    payload = floor_1_payload(
        shop_offers=offers_with_indexes(0, 1, 2, 3), modifiers=[EXTRA_SHOP_OFFER_PAYLOAD]
    )

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert [offer.index for offer in run.shop_offers] == [0, 1, 2, 3]


@pytest.mark.parametrize(
    ("indexes", "modifiers", "message"),
    [
        ((0, 1, 2, 3), [], "at most 3 store offers"),
        ((0, 1, 2, 3), [{"id": "EXTRA_COIN", "pokemon_type": None}], "at most 3 store offers"),
        ((0, 1, 2, 3, 3), [], "at most 3 store offers"),
        ((0, 1, 2, 3, 3), [EXTRA_SHOP_OFFER_PAYLOAD], "at most 4 store offers"),
    ],
)
def test_run_state_rejects_too_many_offers(
    indexes: tuple[int, ...], modifiers: list[dict[str, Any]], message: str
) -> None:
    # Arrange
    payload = floor_1_payload(shop_offers=offers_with_indexes(*indexes), modifiers=modifiers)

    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        RunState.model_validate(payload)


def test_run_state_rejects_the_fourth_store_slot_without_the_extra_offer_modifier() -> None:
    # Arrange
    payload = floor_1_payload(shop_offers=offers_with_indexes(0, 1, 3))

    # Act / Assert
    with pytest.raises(ValidationError, match="store offer indexes must be below 3"):
        RunState.model_validate(payload)


def test_run_state_accepts_the_fourth_store_slot_with_the_extra_offer_modifier() -> None:
    # Arrange
    payload = floor_1_payload(
        shop_offers=offers_with_indexes(0, 1, 3), modifiers=[EXTRA_SHOP_OFFER_PAYLOAD]
    )

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert [offer.index for offer in run.shop_offers] == [0, 1, 3]


@pytest.mark.parametrize(("screen", "floor", "lives"), [("VICTORY", 50, 1), ("GAME_OVER", 1, 0)])
def test_run_state_accepts_no_next_enemy_when_the_run_is_over(
    screen: str, floor: int, lives: int
) -> None:
    # Arrange
    payload = floor_1_payload(screen=screen, floor=floor, lives=lives, next_enemy=None)

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert run.next_enemy is None


def test_run_state_rejects_no_next_enemy_on_lineup() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="next_enemy is required on LINEUP"):
        RunState.model_validate(floor_1_payload(next_enemy=None))


@pytest.mark.parametrize(
    ("screen", "lives"),
    [
        ("LINEUP", 0),
        ("BOSS_BENCH_OVERFLOW", 0),
        ("BOSS_REWARD", 0),
        ("VICTORY", 0),
        ("GAME_OVER", 1),
        ("GAME_OVER", 3),
    ],
)
def test_run_state_rejects_lives_that_do_not_match_the_screen(screen: str, lives: int) -> None:
    # Arrange
    payload = floor_1_payload(screen=screen, lives=lives)

    # Act / Assert
    with pytest.raises(ValidationError, match="lives must be 0 on GAME_OVER and only there"):
        RunState.model_validate(payload)


def reward_payloads() -> list[dict[str, Any]]:
    """Build the three cards proposed to a player who has 3 lives and no modifiers."""
    return [
        {"index": 0, "kind": "LIFE", "available": False, "modifier": None},
        {
            "index": 1,
            "kind": "STATUS",
            "available": True,
            "modifier": {"id": "TYPE_STATUS_EFFECT", "pokemon_type": "Fire"},
        },
        {
            "index": 2,
            "kind": "MODIFIER",
            "available": True,
            "modifier": {"id": "EXTRA_COIN", "pokemon_type": None},
        },
    ]


def boss_screen_payload(**changes: Any) -> dict[str, Any]:
    """Build the payload of a run that has just beaten the first boss, with the given changes."""
    return (
        floor_1_payload(
            screen="BOSS_REWARD",
            floor=10,
            next_enemy=None,
            bench=bench_of(4),
            pending_boss_rewards=reward_payloads(),
        )
        | changes
    )


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
def test_run_state_accepts_no_next_enemy_on_boss_screens(screen: str) -> None:
    # Act
    run = RunState.model_validate(boss_screen_payload(screen=screen))

    # Assert
    assert run.next_enemy is None


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
@pytest.mark.parametrize("enemy_type", ["TRAINER", "BOSS"])
def test_run_state_rejects_a_next_enemy_on_boss_screens(screen: str, enemy_type: str) -> None:
    # Arrange
    next_enemy = trainer_payload(*["onix"] * 6) | {"type": enemy_type}
    payload = boss_screen_payload(screen=screen, next_enemy=next_enemy)

    # Act / Assert
    with pytest.raises(ValidationError, match=f"next_enemy must be null on {screen}"):
        RunState.model_validate(payload)


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
def test_run_state_accepts_a_full_reward_set_after_a_boss(screen: str) -> None:
    # Arrange
    payload = boss_screen_payload(screen=screen)

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert [reward.kind for reward in run.pending_boss_rewards] == list(RewardKind)


def test_run_state_accepts_no_rewards_on_bench_overflow() -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_BENCH_OVERFLOW", bench=bench_of(4), pending_boss_rewards=[]
    )

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert run.pending_boss_rewards == []


def test_run_state_rejects_no_rewards_on_boss_reward() -> None:
    # Arrange
    payload = boss_screen_payload(screen="BOSS_REWARD", pending_boss_rewards=[])

    # Act / Assert
    with pytest.raises(ValidationError, match="rewards are required on BOSS_REWARD"):
        RunState.model_validate(payload)


@pytest.mark.parametrize(
    ("screen", "floor", "lives"),
    [("LINEUP", 1, 3), ("VICTORY", 50, 3), ("GAME_OVER", 1, 0)],
)
@pytest.mark.parametrize("count", [1, 3])
def test_run_state_rejects_rewards_on_other_screens(
    screen: str, floor: int, lives: int, count: int
) -> None:
    # Arrange
    payload = floor_1_payload(
        screen=screen,
        floor=floor,
        lives=lives,
        pending_boss_rewards=reward_payloads()[:count],
    )

    # Act / Assert
    with pytest.raises(ValidationError, match=f"rewards are not allowed on {screen}"):
        RunState.model_validate(payload)


REPEATED_INDEX = [*reward_payloads()[:2], reward_payloads()[2] | {"index": 1}]
REPEATED_KIND = [
    *reward_payloads()[:2],
    reward_payloads()[1]
    | {"index": 2, "modifier": {"id": "TYPE_STATUS_EFFECT", "pokemon_type": "Ice"}},
]


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
@pytest.mark.parametrize(
    ("rewards", "message"),
    [
        (reward_payloads()[:2], "rewards must have indexes 0, 1 and 2"),
        (REPEATED_INDEX, "rewards must have indexes 0, 1 and 2"),
        (REPEATED_KIND, "rewards must have one card of each kind"),
    ],
    ids=["two-rewards", "repeated-index", "repeated-kind"],
)
def test_run_state_rejects_an_incomplete_reward_set(
    screen: str, rewards: list[dict[str, Any]], message: str
) -> None:
    # Arrange
    payload = boss_screen_payload(screen=screen, pending_boss_rewards=rewards)

    # Act / Assert
    with pytest.raises(ValidationError, match=message):
        RunState.model_validate(payload)


def rewards_with(index: int, **changes: Any) -> list[dict[str, Any]]:
    """Build the three cards, with the given fields of one card changed."""
    rewards = reward_payloads()
    rewards[index] |= changes
    return rewards


@pytest.mark.parametrize(("lives", "available"), [(3, False), (2, True), (1, True)])
def test_life_reward_is_available_only_below_three_lives(lives: int, available: bool) -> None:
    # Arrange
    valid = boss_screen_payload(
        screen="BOSS_REWARD",
        lives=lives,
        pending_boss_rewards=rewards_with(0, available=available),
    )
    invalid = valid | {"pending_boss_rewards": rewards_with(0, available=not available)}

    # Act
    run = RunState.model_validate(valid)

    # Assert
    assert run.pending_boss_rewards[0].available is available
    with pytest.raises(ValidationError, match="LIFE reward has the wrong availability"):
        RunState.model_validate(invalid)


@pytest.mark.parametrize(("index", "kind"), [(1, "STATUS"), (2, "MODIFIER")])
def test_other_rewards_are_always_available(index: int, kind: str) -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_REWARD", pending_boss_rewards=rewards_with(index, available=False)
    )

    # Act / Assert
    with pytest.raises(ValidationError, match=f"{kind} reward has the wrong availability"):
        RunState.model_validate(payload)


FIRE_STATUS_PAYLOAD = {"id": "TYPE_STATUS_EFFECT", "pokemon_type": "Fire"}
ICE_STATUS_PAYLOAD = {"id": "TYPE_STATUS_EFFECT", "pokemon_type": "Ice"}
FIRE_DAMAGE_PAYLOAD = {"id": "TYPE_DAMAGE_BOOST", "pokemon_type": "Fire"}
DAMAGE_CARD_PAYLOAD = {"id": "TYPE_DAMAGE_BOOST", "pokemon_type": None}
EXTRA_COIN_PAYLOAD = {"id": "EXTRA_COIN", "pokemon_type": None}


@pytest.mark.parametrize("modifier", [FIRE_STATUS_PAYLOAD, EXTRA_COIN_PAYLOAD])
def test_run_state_rejects_a_repeated_modifier(modifier: dict[str, Any]) -> None:
    # Arrange
    payload = floor_1_payload(modifiers=[modifier, modifier])

    # Act / Assert
    with pytest.raises(ValidationError, match="modifiers must be distinct"):
        RunState.model_validate(payload)


def test_run_state_accepts_modifiers_that_differ_by_id_or_type() -> None:
    # Arrange
    modifiers = [FIRE_STATUS_PAYLOAD, ICE_STATUS_PAYLOAD, FIRE_DAMAGE_PAYLOAD]

    # Act
    run = RunState.model_validate(floor_1_payload(modifiers=modifiers))

    # Assert
    assert run.model_dump(mode="json")["modifiers"] == modifiers


@pytest.mark.parametrize("owned", [FIRE_STATUS_PAYLOAD, EXTRA_COIN_PAYLOAD])
def test_run_state_rejects_a_reward_the_player_already_has(owned: dict[str, Any]) -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_REWARD", modifiers=[owned], pending_boss_rewards=reward_payloads()
    )

    # Act / Assert
    with pytest.raises(ValidationError, match="a reward repeats an owned modifier"):
        RunState.model_validate(payload)


def test_run_state_accepts_a_status_reward_for_another_type() -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_REWARD",
        modifiers=[FIRE_STATUS_PAYLOAD],
        pending_boss_rewards=rewards_with(1, modifier=ICE_STATUS_PAYLOAD),
    )

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert run.pending_boss_rewards[1].modifier == Modifier(
        id=ModifierId.TYPE_STATUS_EFFECT, pokemon_type=PokemonType.ICE
    )


def test_run_state_rejects_two_damage_modifiers_of_different_types() -> None:
    # Arrange
    water_damage = FIRE_DAMAGE_PAYLOAD | {"pokemon_type": "Water"}
    payload = floor_1_payload(modifiers=[FIRE_DAMAGE_PAYLOAD, water_damage])

    # Act / Assert
    with pytest.raises(ValidationError, match="modifiers must be distinct"):
        RunState.model_validate(payload)


def test_run_state_rejects_an_owned_damage_modifier_without_a_type() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="an owned TYPE_DAMAGE_BOOST modifier needs a type"):
        RunState.model_validate(floor_1_payload(modifiers=[DAMAGE_CARD_PAYLOAD]))


def test_run_state_accepts_the_damage_card_when_not_owned() -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_REWARD",
        modifiers=[FIRE_STATUS_PAYLOAD],
        pending_boss_rewards=[
            reward_payloads()[0],
            reward_payloads()[1] | {"modifier": ICE_STATUS_PAYLOAD},
            reward_payloads()[2] | {"modifier": DAMAGE_CARD_PAYLOAD},
        ],
    )

    # Act
    run = RunState.model_validate(payload)

    # Assert
    assert run.pending_boss_rewards[2].modifier == DAMAGE_CARD


def test_run_state_rejects_the_damage_card_once_owned() -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_REWARD",
        modifiers=[FIRE_DAMAGE_PAYLOAD],
        pending_boss_rewards=rewards_with(2, modifier=DAMAGE_CARD_PAYLOAD),
    )

    # Act / Assert
    with pytest.raises(ValidationError, match="a reward repeats an owned modifier"):
        RunState.model_validate(payload)


BOSS_PAYLOAD = {"type": "BOSS", "slots": [{"species_id": "onix", "is_shiny": False}] * 6}


@pytest.mark.parametrize("floor", [10, 20, 30, 40, 50])
def test_run_state_accepts_a_boss_every_ten_floors(floor: int) -> None:
    # Act
    run = RunState.model_validate(floor_1_payload(floor=floor, next_enemy=BOSS_PAYLOAD))

    # Assert
    assert run.floor == floor


@pytest.mark.parametrize("floor", [1, 9, 11, 49])
def test_run_state_rejects_a_boss_on_a_normal_floor(floor: int) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=f"floor {floor} needs a TRAINER enemy"):
        RunState.model_validate(floor_1_payload(floor=floor, next_enemy=BOSS_PAYLOAD))


@pytest.mark.parametrize("floor", [10, 50])
def test_run_state_rejects_a_trainer_on_a_boss_floor(floor: int) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match=f"floor {floor} needs a BOSS enemy"):
        RunState.model_validate(floor_1_payload(floor=floor))


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
@pytest.mark.parametrize("floor", [10, 20, 30, 40])
def test_run_state_accepts_boss_screens_on_the_floor_of_the_beaten_boss(
    screen: str, floor: int
) -> None:
    # Act
    run = RunState.model_validate(boss_screen_payload(screen=screen, floor=floor))

    # Assert
    assert run.floor == floor


@pytest.mark.parametrize("screen", ["BOSS_REWARD", "BOSS_BENCH_OVERFLOW"])
@pytest.mark.parametrize("floor", [1, 9, 11, 41, 50])
def test_run_state_rejects_boss_screens_on_other_floors(screen: str, floor: int) -> None:
    # Act / Assert
    with pytest.raises(
        ValidationError, match=f"{screen} is only possible on floors 10, 20, 30 and 40"
    ):
        RunState.model_validate(boss_screen_payload(screen=screen, floor=floor))


@pytest.mark.parametrize("floor", [1, 40, 49])
def test_run_state_rejects_a_victory_before_the_last_floor(floor: int) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="VICTORY is only possible on floor 50"):
        RunState.model_validate(floor_1_payload(screen="VICTORY", floor=floor, next_enemy=None))


def test_run_state_rejects_two_stacks_with_the_same_id() -> None:
    # Arrange
    first, second = bench_of(2)
    second["stack_id"] = first["stack_id"]

    # Act / Assert
    with pytest.raises(ValidationError, match="stack ids must be distinct"):
        RunState.model_validate(floor_1_payload(bench=[first, second]))


def test_run_state_rejects_identical_copies_in_two_stacks() -> None:
    # Arrange
    first, second = bench_of(2)
    second["species_id"] = first["species_id"]

    # Act / Assert
    with pytest.raises(ValidationError, match="identical copies must share one bench stack"):
        RunState.model_validate(floor_1_payload(bench=[first, second]))


@pytest.mark.parametrize("first_is_shiny", [False, True])
def test_run_state_accepts_a_shiny_stack_next_to_the_same_species(first_is_shiny: bool) -> None:
    # Arrange
    first, second = bench_of(2)
    first["is_shiny"] = first_is_shiny
    second |= {"species_id": first["species_id"], "is_shiny": True}

    # Act
    run = RunState.model_validate(floor_1_payload(bench=[first, second]))

    # Assert
    assert len(run.bench) == 2


@pytest.mark.parametrize(("size", "capacity"), [(0, 4), (3, 4), (4, 5)])
def test_run_state_rejects_a_bench_overflow_with_a_free_slot(size: int, capacity: int) -> None:
    # Arrange
    payload = boss_screen_payload(
        screen="BOSS_BENCH_OVERFLOW", bench=bench_of(size), bench_capacity=capacity
    )

    # Act / Assert
    with pytest.raises(ValidationError, match="BOSS_BENCH_OVERFLOW needs a full bench"):
        RunState.model_validate(payload)


@pytest.mark.parametrize(
    ("model", "payload", "location"),
    [
        (EnemySlot, {"species_id": "", "is_shiny": False}, ("species_id",)),
        (LineupUnit, lineup_unit_payload("", "bulbasaur"), ("uid",)),
        (LineupUnit, lineup_unit_payload("u_01", ""), ("species_id",)),
        (BenchStack, bench_stack_payload(stack_id=""), ("stack_id",)),
        (BenchStack, bench_stack_payload(species_id=""), ("species_id",)),
        (BenchStack, bench_stack_payload(uids=["u_01", ""]), ("uids", 1)),
        (ShopOffer, shop_offer_payload(species_id=""), ("species_id",)),
        (RunState, floor_1_payload(defeated_bosses=["onix", ""]), ("defeated_bosses", 1)),
    ],
)
def test_contract_rejects_an_empty_identifier(
    model: type[BaseModel], payload: dict[str, Any], location: tuple[str | int, ...]
) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        model.model_validate(payload)

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == location
    assert detail["type"] == "string_too_short"
