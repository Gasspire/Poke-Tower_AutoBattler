from typing import Any

import pytest
from pydantic import ValidationError

from poketower.api.schemas import (
    BenchStack,
    BossReward,
    EnemySlot,
    LineupUnit,
    Modifier,
    NextEnemy,
    RewardKind,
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

FIRE_STATUS = Modifier(id=ModifierId.TYPE_STATUS, pokemon_type=PokemonType.FIRE)
FIRE_DAMAGE = Modifier(id=ModifierId.TYPE_DAMAGE, pokemon_type=PokemonType.FIRE)
EXTRA_COIN = Modifier(id=ModifierId.EXTRA_COIN, pokemon_type=None)


@pytest.mark.parametrize("pokemon_type", list(PokemonType))
def test_type_damage_accepts_every_type(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_DAMAGE, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(STATUS_TYPES))
def test_type_status_accepts_types_with_a_status_effect(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_STATUS, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(set(PokemonType) - STATUS_TYPES))
def test_type_status_rejects_types_without_a_status_effect(pokemon_type: PokemonType) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="has no status effect"):
        Modifier(id=ModifierId.TYPE_STATUS, pokemon_type=pokemon_type)


@pytest.mark.parametrize("modifier_id", [ModifierId.TYPE_DAMAGE, ModifierId.TYPE_STATUS])
def test_typed_modifiers_reject_a_missing_type(modifier_id: ModifierId) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="needs a Pokémon type"):
        Modifier(id=modifier_id, pokemon_type=None)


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
        (RewardKind.MODIFIER, FIRE_DAMAGE),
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
        (RewardKind.STATUS, None, "STATUS reward needs a TYPE_STATUS modifier"),
        (RewardKind.STATUS, FIRE_DAMAGE, "STATUS reward needs a TYPE_STATUS modifier"),
        (RewardKind.STATUS, EXTRA_COIN, "STATUS reward needs a TYPE_STATUS modifier"),
        (RewardKind.MODIFIER, None, "MODIFIER reward needs a generic modifier"),
        (RewardKind.MODIFIER, FIRE_STATUS, "MODIFIER reward needs a generic modifier"),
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
